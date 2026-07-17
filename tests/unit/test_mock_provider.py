from ai_fashion_studio.models import AssetRef, ProductAssetBundle
from ai_fashion_studio.providers import MockFashionProvider, ProviderRegistry


def _bundle(description: str) -> ProductAssetBundle:
    return ProductAssetBundle(
        run_id="run-1",
        product_name="Cropped jacket",
        product_description=description,
        front=AssetRef("front", "product_front", "a" * 64),
        model_reference=AssetRef("model", "model_reference", "b" * 64),
    )


def test_mock_provider_is_registered() -> None:
    assert "mock" in ProviderRegistry.available()
    assert isinstance(ProviderRegistry.create("mock"), MockFashionProvider)


def test_mock_analysis_extracts_fidelity_constraints() -> None:
    specification = MockFashionProvider().analyze(
        _bundle("Black long sleeve jacket with 6 buttons and a white logo")
    )

    assert specification.category == "jacket"
    assert specification.primary_color == "black"
    assert specification.fit == "cropped"
    assert specification.sleeve == "long"
    assert "6 buttons" in specification.must_preserve
    assert "logo placement and orientation" in specification.must_preserve
