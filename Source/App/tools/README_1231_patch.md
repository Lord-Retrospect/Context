# Context 1.2.3.1 source patch

The four staged `.b85` segments are independently base85-encoded chunks of one XZ-compressed Git patch. `apply_1231_patch.py` decodes each segment separately, validates the patch target paths, and applies it idempotently during CI.
