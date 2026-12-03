"""Server-reviewed demo declarations. Client names/flags alone confer no provenance."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException

CATALOG_PATH = Path(__file__).with_name('data') / 'demo_catalog.json'


def validate_demo_upload(contents: bytes, filename: str, demo_id: str | None,
                         demo_version: str | None) -> dict[str, Any] | None:
    if demo_id is None and demo_version is None:
        return None  # manual upload, even if name/hash equals a demo
    catalog = json.loads(CATALOG_PATH.read_text(encoding='utf-8'))
    entry = next((r for r in catalog['datasets'] if r['id'] == demo_id), None)
    if (not entry or demo_version != entry['version'] or filename != entry['filename']
            or hashlib.sha256(contents).hexdigest() != entry['sha256']):
        raise HTTPException(422, 'Демонстрационный набор не совпадает с каталогом. Обновите страницу и повторите загрузку из карточки демо.')
    return deepcopy(entry)


def apply_demo_declaration(session: Any, declaration: dict[str, Any]) -> None:
    """Only a server-validated declaration, before the first capture/save."""
    session.dataset.demo_id = declaration['id']
    session.dataset.demo_version = declaration['version']
    for column, description in declaration.get('columns', {}).items():
        if column not in session.dataframe.columns:
            raise ValueError('Demo declaration references an absent column')
        session.column_metadata[column] = {
            **deepcopy(description), 'authority':'demo_catalog', 'version':1,
            'catalog_id':declaration['id'], 'catalog_version':declaration['version'],
        }
