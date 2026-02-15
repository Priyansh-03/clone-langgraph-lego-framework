from lego_framework.pipeline.schema import PipelineConfig, PipelineNodeConfig

def get_complete_tailoring_pipeline_config() -> PipelineConfig:
    """
    Simplified 5-step pipeline with direct text formatting:
    Parse → JobFit → ResumeTailor → Format → PDF
    (Removed ViewModel agent - no LLM needed for formatting)
    """
    return PipelineConfig(
        name="complete_tailoring_pipeline_v4",
        entry_point="parse_node",
        nodes=[
            # STEP 1: Parse Resume PDF
            PipelineNodeConfig(
                id="parse_node",
                agent_id="document-parser-v1",
                inputs_map={
                    "file_path": "context.resume_file",
                    "document_type": "context.doc_type",
                    "source": "context.source"
                },
                next_node="fit_node"
            ),
            
            # STEP 2: Analyze Job Fit
            PipelineNodeConfig(
                id="fit_node",
                agent_id="job-fit-analyzer-v1",
                inputs_map={
                    "resume": "parse_node.output",
                    "job": "context.job_data"
                },
                next_node="tailor_node"
            ),
            
            # STEP 3: Tailor Resume
            PipelineNodeConfig(
                id="tailor_node",
                agent_id="resume_tailor_v1",
                inputs_map={
                    "resume_text": "parse_node.output.text",
                    "job_id": "context.job_id",
                    "job_title": "context.job_title",
                    "job_description": "context.job_description",
                    "matched_skills": "fit_node.output.matched_skills",
                    "missing_skills": "fit_node.output.missing_skills"
                },
                next_node="format_node"
            ),
            
            # STEP 4: Format as Text (takes tailored text directly)
            PipelineNodeConfig(
                id="format_node",
                agent_id="text-formatter-v1",
                inputs_map={
                    "tailored_text": "tailor_node.output.tailored_resume_text",
                    "job_id": "tailor_node.output.job_id"
                },
                next_node="pdf_node"
            ),
            
            # STEP 5: Generate PDF from Formatted Text
            PipelineNodeConfig(
                id="pdf_node",
                agent_id="text-to-pdf-generator-v1",
                inputs_map={
                    "document_id": "parse_node.output.document_id",
                    "formatted_text": "format_node.output.formatted_text",
                    "template_id": "tailored_resume"
                },
                next_node=None
            )
        ]
    )
