import importlib
import json

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def main_module():
    # import_module returns the real submodule; `from amman_catering_project
    # import main` would give the main() function defined in __init__.py
    return importlib.import_module('amman_catering_project.main')


@pytest.fixture
def accounts_file(tmp_path, monkeypatch, main_module):
    """Point the app at a temporary accounts file so tests never touch real data."""
    path = tmp_path / 'accounts.json'
    monkeypatch.setattr(main_module, 'accounts_path_absolute', path)
    return path


# patch in temporary accounts file for tests
@pytest.fixture
def client(accounts_file, main_module):
    return TestClient(main_module.app)


@pytest.fixture
def sample_accounts():
    return [
        {
            'name': 'Amman Catering',
            'address': 'Unit 4 Tabernacle Road',
            'main_contact': 'David Rees',
            'credit': 1000.0,
            'jobs': ['0001', '0003'],
            'contact_email': 'david@acewales.com',
            'contact_phone': '01269 822833',
            'id': 1,
        },
        {
            'name': 'Test Ffion',
            'address': '86 Avondale Gardens South, Cardiff CF11 7DZ',
            'main_contact': 'Ffion Rees',
            'credit': 0.0,
            'jobs': [],
            'contact_email': 'ffionrees@gmail.com',
            'contact_phone': '01269 596001',
            'id': 2,
        },
    ]


@pytest.fixture
def seeded_accounts(accounts_file, sample_accounts):
    """Write the sample accounts to the temporary file and return them."""
    accounts_file.write_text(json.dumps(sample_accounts, indent=4))
    return sample_accounts


@pytest.fixture
def new_account_payload():
    return {
        'name': 'New Catering',
        'address': '1 Test Street',
        'main_contact': 'Test Person',
        'credit': 50.0,
        'jobs': ['0007'],
        'contact_email': 'test@example.com',
        'contact_phone': '01234 567890',
    }
