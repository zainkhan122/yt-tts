"""Guard the cover-system ownership boundaries against future drift."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_cover_lab_is_only_a_compatibility_surface():
    from tools import cover_lab, cover_make
    assert cover_lab.make_concepts is cover_make.make_concepts
    assert not hasattr(cover_make, "audit")
    assert not hasattr(cover_make, "apply")
    assert callable(cover_lab.audit) and callable(cover_lab.apply)


def test_cover_validate_delegates_to_rules():
    from tools import cover_rules, cover_validate
    from PIL import Image, ImageDraw
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "cover.jpg"
        image = Image.new("RGB", cover_rules.CANVAS, "#f4ead6")
        ImageDraw.Draw(image).rectangle((70, 350, 1000, 600), fill="#332255")
        image.save(path)
        assert cover_validate.validate(path, "CAN AI RUN YOUR PC?") is (
            cover_rules.validate_image(path, headline="CAN AI RUN YOUR PC?") == []
        )


def test_shared_rules_and_compositor_agree_on_three_layout_contract():
    from tools import cover_rules, cover_make
    assert cover_rules.LAYOUTS == ("bleed", "window", "split")
    assert cover_make.LAYOUTS == cover_rules.LAYOUTS
    assert cover_rules.CANVAS == (cover_make.W, cover_make.H)
