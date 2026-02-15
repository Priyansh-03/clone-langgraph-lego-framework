from lego_framework.pipeline.schema import PipelineConfig, PipelineNodeConfig

def get_hiring_pipeline_config() -> PipelineConfig:
    return PipelineConfig(
        name="hiring_assistant_v2",
        entry_point="parse_doc_node",
        nodes=[
            # 1. PARSE (Revised Agent)
            PipelineNodeConfig(
                id="parse_doc_node",
                agent_id="document-parser-v1",
                inputs_map={
                    # "file_path": "context.input_file",
                    # "document_type": "context.doc_type"
                    # But wait, DocumentParseInput has nested structure? No, flat.
                    # We map context keys to the agent input fields.
                    "file_path": "context.input_file",
                    "document_type": "context.doc_type",
                    "source": "context.doc_source"
                },
                next_node="analyze_job_node"
            ),
            
            # 2. ANALYZE (Unchanged)
            PipelineNodeConfig(
                id="analyze_job_node",
                agent_id="job_analyzer_v1",
                inputs_map={"job_text": "context.job_description"},
                next_node="tailor_node"
            ),
            
            # 3. TAILOR (Unchanged Logic, Wired to Parser)
            PipelineNodeConfig(
                id="tailor_node",
                agent_id="resume_tailor_v1",
                inputs_map={
                    # Previous agent returned DocumentArtifact(text=...)
                    # We map 'resume_text' input to 'text' field of output
                    "resume_text": "parse_doc_node.output.text",
                    "requirements": "analyze_job_node.output.requirements"
                },
                next_node=None
            )
        ]
    )
