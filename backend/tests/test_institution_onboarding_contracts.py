from pydantic import ValidationError
import pytest

from app.schemas.institution import InstitutionRegistrationRequest


def test_institution_registration_normalizes_name_and_slug() -> None:
    payload = InstitutionRegistrationRequest(
        name="  AVN   Institute of Engineering & Technology ",
        slug="avniet", city="Ibrahimpatnam", country="India",
    )
    assert payload.name == "AVN Institute of Engineering & Technology"
    assert payload.slug == "avniet"
    assert payload.country == "India"


@pytest.mark.parametrize("slug", ["AVNIET", "avniet college", "-avniet", "avniet-"])
def test_institution_slug_must_be_url_safe(slug: str) -> None:
    with pytest.raises(ValidationError):
        InstitutionRegistrationRequest(name="AVN Institute", slug=slug)


def test_institution_name_must_be_meaningful() -> None:
    with pytest.raises(ValidationError):
        InstitutionRegistrationRequest(name="  x ", slug="sample-college")
