from lego_framework.pipeline.schema import PipelineConfig, PipelineNodeConfig

def get_job_fit_pipeline_config() -> PipelineConfig:
    return PipelineConfig(
        name="job_fit_pipeline_v1",
        entry_point="parse_resume_node",
        nodes=[
            # 1. PARSE RESUME (Reused Lego Block)
            PipelineNodeConfig(
                id="parse_resume_node",
                agent_id="document-parser-v1",
                inputs_map={
                    "file_path": "context.input_file",
                    "document_type": "context.doc_type",
                    "source": "context.source"
                },
                next_node="job_fit_node"
            ),
            
            # 2. MATCH RESUME (New Lego Block)
            PipelineNodeConfig(
                id="job_fit_node",
                agent_id="job-fit-analyzer-v1",
                inputs_map={
                    "resume": "parse_resume_node.output", 
                    "job": "context.job_json"
                },
                next_node="resume_generator_node" 
            ),

            # 3. GENERATE TAILORED RESUME (Resume Lego Block)
            # Replaces generic JsonToPdfAgent with specialized ResumePdfGeneratorAgent
            PipelineNodeConfig(
                id="resume_generator_node",
                agent_id="resume-pdf-generator-v1",
                inputs_map={
                    "resume_document_id": "parse_resume_node.output.document_id",
                    "resume_content": "parse_resume_node.output", 
                    # We pass the full job object as a list.
                    # In this batch pipeline, 'context.job_json' is a single dict.
                    # The LangGraph wrapper or Agent logic might need to handle the list wrapping if strict.
                    # BUT, our Agent expects List[Dict].
                    # We can map "job_descriptions" to "context.job_json",
                    # but if context.job_json is a Dict, pydantic validation might fail if it expects List.
                    # HACK: For this example, we assume context.job_json is strictly what we pass.
                    # Let's verify how context is populated in main.py.
                    # main.py passes `job_json: job_data`.
                    # To satisfy List[Dict], we should update main.py to pass `jobs: [job_data]`.
                    "job_descriptions": "context.jobs_list", 
                    "template_id": "job_match_report"
                },
                next_node=None
            )
        ]
    )
