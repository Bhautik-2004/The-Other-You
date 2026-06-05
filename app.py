from __future__ import annotations

from ui import build_app


demo = build_app()


if __name__ == "__main__":
    demo.launch(css=getattr(demo, "_the_other_you_css", None))
