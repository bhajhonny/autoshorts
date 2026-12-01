"""python -m hanuman [web] ...   ->  'web' starts the local UI, anything else is the CLI (see studio.py)."""
import sys

if len(sys.argv) > 1 and sys.argv[1] == "web":
    from .web import serve
    serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8787)
else:
    from .studio import main
    main()
