# Resume Factory: Scaled Pipeline

This project is now a semi-automated pipeline for handling many different resume styles.

## The Scaled Workflow

1.  **Process New Templates**:
    I've added 11 new templates to `test samples/`. 
    Run `python3 batch_converters.py` to move them to `templates/` and convert them to the Resume Factory format.

2.  **Discover Required Data**:
    Run `python3 schema_validator.py` to scan all templates for required keys.
    Then, check exactly what a template needs:
    ```bash
    python3 show_form_fields.py --template 4
    ```

3.  **Unified Rendering & Batching**:
    The `pipeline.py` script is the new high-level entry point. It automatically maps your data to the right keys.
    ```bash
    # Render a single template
    python3 pipeline.py --template 4

    # Render ALL functional templates at once
    python3 pipeline.py --template all
    ```

## Success & Field Mapping
The pipeline currently supports two types of templates:
- **Modular (Structured)**: Templates like `raw` and `base` that use our full JSON schema (loops, nested objects).
- **Classic (Flat)**: Newer templates like `4, 6, 8, 10, 11` that use flat keys like `FULL_NAME`.

The `pipeline.py` automatically maps your data to both types.

## Current Status
- **Working Styles**: `raw`, `base`, `4`, `6`, `8`, `10`, `11`.
- **Outputs**: All generated files are placed in the `output/` directory.
