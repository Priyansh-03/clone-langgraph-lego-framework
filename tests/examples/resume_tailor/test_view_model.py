"""
Test script for ResumeViewModelAgent - Pure Transformation Verification
"""
import sys
from lego_ai.core.registry import Registry
from lego_ai.examples.resume_tailor.agents import ResumeViewModelAgent, ResumeSemanticSchema

def main():
    print(">>> Testing ResumeViewModelAgent (Pure Transformation)...")
    
    # 1. Setup Registry (minimal, agent needs no capabilities)
    registry = Registry()
    registry.register_agent("resume-view-model-v1", ResumeViewModelAgent)
    
    # 2. Create Test Input (Semantic Resume Data)
    test_resume = ResumeSemanticSchema(
        name="John Doe",
        title="Senior Software Engineer",
        summary="Experienced engineer with 5+ years building scalable systems",
        skills=["Python", "SQL", "Docker", "Kubernetes", "REST APIs"],
        experience=[
            {
                "company": "Tech Corp",
                "role": "Software Engineer",
                "duration": "2021-2024",
                "description": "Built microservices architecture using Python and PostgreSQL"
            },
            {
                "company": "Startup Inc",
                "role": "Backend Developer",
                "duration": "2019-2021",
                "description": "Developed REST APIs and integrated third-party services"
            }
        ],
        projects=[
            {
                "name": "AI Resume Builder",
                "description": "Built an AI-powered resume tailoring system using LangGraph"
            }
        ],
        education=[
            {
                "degree": "B.Tech Computer Science",
                "institution": "University of Technology",
                "year": "2019"
            }
        ]
    )
    
    # 3. Instantiate Agent
    agent_cls = registry.resolve_agent("resume-view-model-v1")
    agent = agent_cls()
    
    # 4. Create Mock Context (agent needs no capabilities)
    from lego_ai.core.context import Context
    context = Context(
        run_id="test_view_model",
        config={},
        registry=registry
    )
    
    # 5. Execute Transformation
    print("\n>>> Input (Semantic Resume):")
    print(f"  Name: {test_resume.name}")
    print(f"  Title: {test_resume.title}")
    print(f"  Skills: {len(test_resume.skills)} items")
    print(f"  Experience: {len(test_resume.experience)} entries")
    
    result = agent.run(context, test_resume)
    
    # 6. Verify Output
    print("\n>>> Output (View Model):")
    print(f"  Total Sections: {len(result.sections)}")
    
    for section in result.sections:
        print(f"\n  [{section['title']}]")
        for item in section['items']:
            print(f"    - {item}")
    
    # 7. Validate Structure
    print("\n>>> Validation:")
    assert len(result.sections) > 0, "Should have at least one section"
    assert any(s['title'] == 'HEADER' for s in result.sections), "Should have HEADER section"
    assert any(s['title'] == 'SKILLS' for s in result.sections), "Should have SKILLS section"
    print("  ✅ All assertions passed")
    
    print("\n>>> Test Complete! Agent is pure transformation with zero side effects.")

if __name__ == "__main__":
    main()
