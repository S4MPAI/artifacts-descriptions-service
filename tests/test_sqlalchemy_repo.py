import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.contracts import (
    DescriptionCreate,
    ExhibitCreate,
    PhotoCreate,
    PhotoGroupCreate,
)
from app.db.models import Base, Material, PromptVersion
from app.db.sqlalchemy_repo import SQLAlchemyMuseumRepository


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestSession() as s:
        yield s
    engine.dispose()


@pytest.fixture()
def repo(session: Session):
    return SQLAlchemyMuseumRepository(session)


def test_create_exhibit_creates_new_material(session, repo):
    rec = repo.create_exhibit(ExhibitCreate(title="Ваза", material="керамика"))
    assert rec.id.isdigit()
    assert rec.material == "керамика"

    materials = session.execute(select(Material)).scalars().all()
    assert len(materials) == 1
    assert materials[0].name == "керамика"


def test_create_exhibit_reuses_existing_material(session, repo):
    r1 = repo.create_exhibit(ExhibitCreate(title="Ваза", material="керамика"))
    r2 = repo.create_exhibit(ExhibitCreate(title="Чаша", material="  керамика  "))
    assert r1.material == r2.material == "керамика"

    materials = session.execute(select(Material)).scalars().all()
    assert len(materials) == 1


def test_create_exhibit_without_material(session, repo):
    rec = repo.create_exhibit(ExhibitCreate(title="Без материала"))
    assert rec.material is None

    materials = session.execute(select(Material)).scalars().all()
    assert materials == []


def test_create_photo_group_requires_existing_exhibit(repo):
    with pytest.raises(ValueError, match="не найден"):
        repo.create_photo_group(PhotoGroupCreate(exhibit_id="999"))


def test_create_photo_group_ok(session, repo):
    exhibit = repo.create_exhibit(ExhibitCreate(title="Ваза"))
    group = repo.create_photo_group(PhotoGroupCreate(exhibit_id=exhibit.id))
    assert group.exhibit_id == exhibit.id
    assert group.id.isdigit()


def test_create_description_resolves_prompt_version(session, repo):
    exhibit = repo.create_exhibit(ExhibitCreate(title="Ваза"))
    group = repo.create_photo_group(PhotoGroupCreate(exhibit_id=exhibit.id))

    pv = PromptVersion(version="v1", template_text="Шаблон")
    session.add(pv)
    session.flush()

    desc = repo.create_description(
        DescriptionCreate(
            group_id=group.id,
            prompt_version_id="v1",
            model_name="gpt-test",
            text="Описание вазы",
            char_count=13,
            validation_issues=[],
        )
    )
    assert desc.prompt_version_id == str(pv.id)
    assert desc.group_id == group.id


def test_create_description_missing_prompt_version_raises(session, repo):
    exhibit = repo.create_exhibit(ExhibitCreate(title="Ваза"))
    group = repo.create_photo_group(PhotoGroupCreate(exhibit_id=exhibit.id))

    with pytest.raises(ValueError, match="не найдена"):
        repo.create_description(
            DescriptionCreate(
                group_id=group.id,
                prompt_version_id="v999",
                model_name="gpt-test",
                text="Текст",
                char_count=4,
                validation_issues=[],
            )
        )


def test_create_description_prompt_version_none(session, repo):
    exhibit = repo.create_exhibit(ExhibitCreate(title="Ваза"))
    group = repo.create_photo_group(PhotoGroupCreate(exhibit_id=exhibit.id))

    desc = repo.create_description(
        DescriptionCreate(
            group_id=group.id,
            prompt_version_id=None,
            model_name="gpt-test",
            text="Текст",
            char_count=4,
            validation_issues=[],
        )
    )
    assert desc.prompt_version_id is None


def test_create_and_list_photos(session, repo):
    exhibit = repo.create_exhibit(ExhibitCreate(title="Ваза"))
    group = repo.create_photo_group(PhotoGroupCreate(exhibit_id=exhibit.id))

    photos = repo.create_photos([
        PhotoCreate(
            group_id=group.id,
            file_id="guid-1",
            storage_path="/tmp/1.jpg",
            original_name="1.jpg",
            order_index=0,
        ),
        PhotoCreate(
            group_id=group.id,
            file_id="guid-2",
            storage_path="/tmp/2.jpg",
            original_name="2.jpg",
            order_index=1,
        ),
    ])
    assert len(photos) == 2

    listed = repo.list_photos_by_group(group.id)
    assert [p.file_id for p in listed] == ["guid-1", "guid-2"]


def test_invalid_id_raises(repo):
    with pytest.raises(ValueError):
        repo.get_exhibit("not-a-number")