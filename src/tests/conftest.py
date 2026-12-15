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
def accounts_module():
    return importlib.import_module('amman_catering_project.company_accounts')


@pytest.fixture
def customers_module():
    return importlib.import_module('amman_catering_project.customers')


@pytest.fixture
def accounts_file(tmp_path, monkeypatch, accounts_module):
    """Point the app at a temporary accounts file so tests never touch real data."""
    path = tmp_path / 'accounts.json'
    monkeypatch.setattr(accounts_module, 'accounts_path_absolute', path)
    return path


@pytest.fixture
def customers_file(tmp_path, monkeypatch, customers_module):
    """Point the app at a temporary customers file so tests never touch real data."""
    path = tmp_path / 'customers.json'
    monkeypatch.setattr(customers_module, 'customers_path_absolute', path)
    return path


@pytest.fixture
def jobs_module():
    return importlib.import_module('amman_catering_project.jobs')


@pytest.fixture
def staff_module():
    return importlib.import_module('amman_catering_project.amman_catering_staff')


@pytest.fixture
def jobs_file(tmp_path, monkeypatch, jobs_module):
    """Point the app at a temporary jobs file so tests never touch real data."""
    path = tmp_path / 'jobs.json'
    monkeypatch.setattr(jobs_module, 'jobs_path_absolute', path)
    return path


@pytest.fixture
def staff_file(tmp_path, monkeypatch, staff_module):
    """Point the app at a temporary staff file so tests never touch real data."""
    path = tmp_path / 'amman_catering_staff.json'
    monkeypatch.setattr(staff_module, 'staff_path_absolute', path)
    return path


# patch in temporary data files for tests
@pytest.fixture
def client(accounts_file, customers_file, jobs_file, staff_file, main_module):
    return TestClient(main_module.app)


@pytest.fixture
def sample_accounts():
    return [
        {
            'name': 'Amman Catering',
            'address': 'Unit 4 Tabernacle Road',
            'main_contact': 'CU-0001',
            'credit': '1000.00',
            'company_account_contact_email': 'david@acewales.com',
            'company_account_contact_number': '01269822833',
            'id': 'CA-0001',
        },
        {
            'name': 'Test Ffion',
            'address': '86 Avondale Gardens South, Cardiff CF11 7DZ',
            'main_contact': None,
            'credit': '0.00',
            'company_account_contact_email': 'ffionrees@gmail.com',
            'company_account_contact_number': '01269596001',
            'id': 'CA-0002',
        },
    ]


@pytest.fixture
def sample_customers():
    return [
        {
            'name': 'David Rees',
            'company_account': 'CA-0001',
            'customer_contact_email': 'david@acewales.com',
            'customer_contact_number': '01269822833',
            'id': 'CU-0001',
        },
        {
            'name': 'Ffion Rees',
            'company_account': 'CA-0002',
            'customer_contact_email': 'ffionrees@gmail.com',
            'customer_contact_number': '01269596001',
            'id': 'CU-0002',
        },
    ]


@pytest.fixture
def seeded_accounts(accounts_file, sample_accounts):
    """Write the sample accounts to the temporary file and return them."""
    accounts_file.write_text(json.dumps(sample_accounts, indent=4))
    return sample_accounts


@pytest.fixture
def seeded_customers(customers_file, sample_customers):
    """Write the sample customers to the temporary file and return them."""
    customers_file.write_text(json.dumps(sample_customers, indent=4))
    return sample_customers


@pytest.fixture
def new_account_payload():
    return {
        'name': 'New Catering',
        'address': '1 Test Street',
        'main_contact': None,
        'credit': '50.00',
        'company_account_contact_email': 'test@example.com',
        'company_account_contact_number': '01234567890',
    }


@pytest.fixture
def new_customer_payload():
    return {
        'name': 'New Customer',
        'company_account': 'CA-0001',
        'customer_contact_email': 'new@example.com',
        'customer_contact_number': '07700900123',
    }


@pytest.fixture
def sample_jobs():
    # JB-0001 is for Customer CU-0001, who belongs to Company Account CA-0001.
    # JB-0002 is for Customer CU-0002, who belongs to Company Account CA-0002.
    return [
        {
            'name': 'Wedding buffet',
            'company_account': 'CA-0001',
            'customer': 'CU-0001',
            'details': 'Buffet for 80 guests',
            'cost': '1200.00',
            'request_date': '2026-12-01T09:00:00Z',
            'completion_date': '2026-12-20T18:00:00Z',
            'id': 'JB-0001',
        },
        {
            'name': 'Office lunch',
            'company_account': 'CA-0002',
            'customer': 'CU-0002',
            'details': '',
            'cost': '150.50',
            'request_date': '2026-12-05T12:00:00Z',
            'completion_date': None,
            'id': 'JB-0002',
        },
    ]


@pytest.fixture
def sample_staff():
    return [
        {
            'name': 'Megan Davies',
            'role': 'Head chef',
            'staff_contact_email': 'megan@acewales.com',
            'staff_contact_number': '07700900001',
            'id': 'AC-0001',
        },
        {
            'name': 'Owen Price',
            'role': 'Driver',
            'staff_contact_email': '',
            'staff_contact_number': '07700900002',
            'id': 'AC-0002',
        },
    ]


@pytest.fixture
def seeded_jobs(jobs_file, sample_jobs):
    """Write the sample jobs to the temporary file and return them."""
    jobs_file.write_text(json.dumps(sample_jobs, indent=4))
    return sample_jobs


@pytest.fixture
def seeded_staff(staff_file, sample_staff):
    """Write the sample staff to the temporary file and return them."""
    staff_file.write_text(json.dumps(sample_staff, indent=4))
    return sample_staff


@pytest.fixture
def new_job_payload():
    return {
        'name': 'New job',
        'company_account': 'CA-0001',
        'customer': 'CU-0001',
        'details': 'Canapes for 30',
        'cost': '300.00',
        'request_date': '2026-12-10T10:00:00Z',
        'completion_date': None,
    }


@pytest.fixture
def new_staff_payload():
    return {
        'name': 'New Staff',
        'role': 'Waiter',
        'staff_contact_email': 'new.staff@example.com',
        'staff_contact_number': '07700900003',
    }
