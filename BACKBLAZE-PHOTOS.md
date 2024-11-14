# Photographic inputs

Published photographs are stored in Backblaze. Before opening the local slides or building this revision, run python3 .photo-archive/restore.py from the checkout. It verifies every SHA-256 and preserves existing edits. The teaching website performs this step during its build. Private slideshow photographs require authorized access to the private Backblaze bucket.
