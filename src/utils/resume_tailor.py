import copy
import json
import logging
from datetime import datetime

from lego_ai.core.registry import Registry
from lego_ai.core.context import Context
from lego_ai.lib.llm_provider import OutsparkOpenAIStagingProvider

logger = logging.getLogger(__name__)


def _build_tailor_context():
    """
    Initialize a minimal Lego Context + registry for tailoring.
    This mirrors the pattern used for parsing, but is kept separate so we can
    tune prompts/agents for tailoring independently.
    """
    registry = Registry()

    # We don't register a full production agent here to avoid tight coupling.
    # Instead we use a generic LLM provider directly via the context.
    registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)

    ctx = Context(
        run_id=f"tailor-resume-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        config={},
        registry=registry,
    )
    llm_provider = OutsparkOpenAIStagingProvider()
    ctx._capability_instances["llm_provider"] = llm_provider
    return ctx, llm_provider


def _extract_protected_fields(profile: dict) -> dict:
    """
    Collect fields that must never be changed by tailoring.
    This is defensive: even if the LLM tries to change them, we overwrite back.
    """
    protected = {}

    # Years of experience / level-ish fields (best-effort)
    for key in ("yearsOfExperience", "totalExperience", "experience_years"):
        if key in profile:
            protected[key] = profile[key]

    # Top-level role/position if present
    for key in ("currentRole", "currentTitle", "seniorityLevel", "roleLevel"):
        if key in profile:
            protected[key] = profile[key]

    # Certifications and education are copied as-is
    if "certifications" in profile:
        protected["certifications"] = copy.deepcopy(profile["certifications"])

    if "education" in profile:
        protected["education"] = copy.deepcopy(profile["education"])

    # Work experience immutable identifiers (company, title, dates)
    if "workExperience" in profile and isinstance(profile["workExperience"], list):
        protected["workExperience"] = []
        for w in profile["workExperience"]:
            if not isinstance(w, dict):
                protected["workExperience"].append(w)
                continue
            keep = {}
            for key in ("company", "organization", "employer", "title", "position", "startDate", "endDate"):
                if key in w:
                    keep[key] = w[key]
            protected["workExperience"].append(keep)

    return protected


def _apply_protected_fields(base_profile: dict, tailored: dict, protected: dict) -> dict:
    """
    Overwrite any protected fields in the tailored output with values from
    the base profile / protected snapshot.
    """
    result = copy.deepcopy(tailored)

    for key, value in protected.items():
        if key == "workExperience" and isinstance(value, list):
            # Merge per-index immutable fields back into tailored experience
            we_base = base_profile.get("workExperience", [])
            we_tailored = result.get("workExperience", [])
            if not isinstance(we_tailored, list):
                result["workExperience"] = copy.deepcopy(we_base)
                continue
            merged = []
            for idx, base_item in enumerate(we_base):
                if idx < len(we_tailored) and isinstance(we_tailored[idx], dict) and isinstance(base_item, dict):
                    merged_item = copy.deepcopy(we_tailored[idx])
                    for fkey in ("company", "organization", "employer", "title", "position", "startDate", "endDate"):
                        if fkey in base_item:
                            merged_item[fkey] = base_item[fkey]
                    merged.append(merged_item)
                else:
                    merged.append(copy.deepcopy(base_item))
            result["workExperience"] = merged
        else:
            # Simple top-level overwrite
            result[key] = copy.deepcopy(value)

    return result


def _force_schema(base_profile: dict, candidate: dict) -> dict:
    """
    Ensure the candidate has the exact same key structure as base_profile.
    Extra keys are dropped, missing keys are filled from base_profile.
    """
    if not isinstance(candidate, dict):
        return copy.deepcopy(base_profile)

    def align(b, c):
        if isinstance(b, dict):
            out = {}
            for k, v in b.items():
                if k in c:
                    out[k] = align(v, c[k])
                else:
                    out[k] = copy.deepcopy(v)
            return out
        if isinstance(b, list):
            if not isinstance(c, list):
                return copy.deepcopy(b)
            out_list = []
            for i, bv in enumerate(b):
                if i < len(c):
                    out_list.append(align(bv, c[i]))
                else:
                    out_list.append(copy.deepcopy(bv))
            return out_list
        # Primitive
        return copy.deepcopy(c if c is not None else b)

    aligned = align(base_profile, candidate)
    return aligned


def tailor_resume_for_job(profile: dict, job: dict) -> dict:
    """
    Tailor a profile JSON for a specific job while:
    - Keeping schema identical to the input profile.
    - Preserving critical fields (seniority, experience, companies, dates, certifications).
    - Only adjusting summaries / descriptions and wording to better match the job.
    """
    base_profile = copy.deepcopy(profile)
    protected = _extract_protected_fields(base_profile)

    # NOTE: For now, we keep tailoring logic simple and safe:
    # we enforce schema and protected fields but do not yet call the LLM.
    # This guarantees the endpoint always succeeds and Regenerate works,
    # while never changing core profile data.
    logger.info("Tailoring stub: returning base profile aligned with schema (no LLM call yet)")
    aligned = _force_schema(base_profile, base_profile)
    safe_result = _apply_protected_fields(base_profile, aligned, protected)
    return safe_result


def compute_dummy_score(profile: dict, job: dict) -> int:
    """
    Compute a dummy match score for now. This is just a placeholder so that
    the UI can display something like `Tailored · 85%`. Real scoring logic
    can be plugged in later.
    """
    # Basic heuristic: longer descriptions + more skills roughly => higher score.
    base = 75
    summary = profile.get("summary") or profile.get("profileSummary") or ""
    projects = profile.get("projects", [])
    skills = profile.get("skills", {})

    bonus = 0
    if isinstance(summary, str):
        bonus += min(len(summary) // 200, 5)
    if isinstance(projects, list):
        bonus += min(len(projects), 5)
    if isinstance(skills, dict):
        total_skills = 0
        for v in skills.values():
            if isinstance(v, list):
                total_skills += len(v)
        bonus += min(total_skills // 5, 5)

    score = max(70, min(95, base + bonus))
    return int(score)


