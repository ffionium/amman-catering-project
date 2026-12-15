import json

import pytest


def saved_customers(path):
    return json.loads(path.read_text())


### Schema: stored records must match the Customer model ###


def test_sample_customers_match_the_customer_model(sample_customers, customers_module):
    for record in sample_customers:
        customers_module.Customer.model_validate(record)


def test_real_customers_data_matches_the_customer_model(customers_module):
    for record in customers_module.load_customers():
        customers_module.Customer.model_validate(record)


def test_real_data_lookups_point_at_existing_records(accounts_module, customers_module):
    account_ids = {a['id'] for a in accounts_module.load_accounts()}
    customer_ids = {c['id'] for c in customers_module.load_customers()}

    for customer in customers_module.load_customers():
        assert customer['company_account'] in account_ids
    for account in accounts_module.load_accounts():
        assert (
            account['main_contact'] is None or account['main_contact'] in customer_ids
        )


### GET /customers/{customer_id} ###


def test_read_customer_found(client, seeded_customers):
    response = client.get('/customers/CU-0002')

    assert response.status_code == 200
    assert response.json()['customer'] == seeded_customers[1]


def test_read_customer_not_found(client, seeded_customers):
    response = client.get('/customers/CU-0099')

    assert response.json() == {'message': 'Customer CU-0099 not found.'}


@pytest.mark.parametrize('bad_id', ['abc', '1', 'CA-0001'])
def test_read_customer_rejects_badly_formatted_id(client, seeded_customers, bad_id):
    assert client.get(f'/customers/{bad_id}').status_code == 422


### POST /customers ###


def test_create_customer_gets_next_id(
    client, seeded_accounts, customers_file, seeded_customers, new_customer_payload
):
    response = client.post('/customers', json=new_customer_payload)

    assert response.json() == {'message': 'Customer created successfully'}
    assert saved_customers(customers_file)[-1] == {
        **new_customer_payload,
        'id': 'CU-0003',
    }


def test_create_customer_in_missing_file_gets_id_cu_0001(
    client, seeded_accounts, customers_file, new_customer_payload
):
    client.post('/customers', json=new_customer_payload)

    assert saved_customers(customers_file)[0]['id'] == 'CU-0001'


def test_create_customer_requires_an_existing_account(
    client, seeded_accounts, customers_file, new_customer_payload
):
    new_customer_payload['company_account'] = 'CA-0099'

    response = client.post('/customers', json=new_customer_payload)

    assert response.json() == {
        'message': "Customer's Company Account CA-0099 not found."
    }
    assert not customers_file.exists()


@pytest.mark.parametrize(
    'missing_field', ['name', 'company_account', 'customer_contact_number']
)
def test_create_customer_requires_mandatory_fields(
    client, seeded_accounts, customers_file, new_customer_payload, missing_field
):
    del new_customer_payload[missing_field]

    assert client.post('/customers', json=new_customer_payload).status_code == 422
    assert not customers_file.exists()


@pytest.mark.parametrize(
    'bad_number', ['07700 900123', '07700-900123', 'abc', '', 7700900123]
)
def test_create_customer_rejects_contact_number_that_is_not_only_digits(
    client, seeded_accounts, customers_file, new_customer_payload, bad_number
):
    new_customer_payload['customer_contact_number'] = bad_number

    assert client.post('/customers', json=new_customer_payload).status_code == 422
    assert not customers_file.exists()


def test_create_customer_rejects_account_that_is_not_an_id(
    client, seeded_accounts, customers_file, new_customer_payload
):
    new_customer_payload['company_account'] = 'Amman Catering'

    assert client.post('/customers', json=new_customer_payload).status_code == 422
    assert not customers_file.exists()


### PATCH /customers/{customer_id} ###


def test_update_customer_changes_fields(
    client, seeded_accounts, customers_file, seeded_customers
):
    response = client.patch(
        '/customers/CU-0001', json={'name': 'Renamed', 'company_account': 'CA-0002'}
    )

    assert response.json() == {'message': 'Customer CU-0001 has now been updated.'}
    saved = saved_customers(customers_file)
    assert saved[0] == {
        **seeded_customers[0],
        'name': 'Renamed',
        'company_account': 'CA-0002',
    }
    assert saved[1] == seeded_customers[1]


@pytest.mark.parametrize('bad_field', ['bogus', 'id', 'address', 'account_id'])
def test_update_customer_rejects_unknown_field(
    client, seeded_accounts, customers_file, seeded_customers, bad_field
):
    before = customers_file.read_text()

    response = client.patch('/customers/CU-0001', json={bad_field: 'value'})

    assert 'Unable to update Customer CU-0001' in response.json()['message']
    assert customers_file.read_text() == before


def test_update_customer_rejects_contact_number_that_is_not_only_digits(
    client, seeded_accounts, customers_file, seeded_customers
):
    before = customers_file.read_text()

    response = client.patch(
        '/customers/CU-0001', json={'customer_contact_number': '0123 456'}
    )

    assert 'Unable to update Customer CU-0001' in response.json()['message']
    assert customers_file.read_text() == before


def test_update_customer_requires_an_existing_account(
    client, seeded_accounts, customers_file, seeded_customers
):
    before = customers_file.read_text()

    response = client.patch('/customers/CU-0001', json={'company_account': 'CA-0099'})

    assert 'Company Account CA-0099 not found' in response.json()['message']
    assert customers_file.read_text() == before


def test_update_customer_not_found(client, seeded_accounts, seeded_customers):
    response = client.patch('/customers/CU-0099', json={'name': 'Nobody'})

    assert response.json() == {'message': 'Customer CU-0099 not found.'}


### DELETE /customers/{customer_id} ###


def test_delete_customer_removes_only_that_customer(
    client, customers_file, seeded_customers
):
    response = client.delete('/customers/CU-0001')

    assert response.json() == {'message': 'Customer CU-0001 has now been deleted.'}
    assert saved_customers(customers_file) == [seeded_customers[1]]


def test_delete_customer_not_found(client, customers_file, seeded_customers):
    before = customers_file.read_text()

    response = client.delete('/customers/CU-0099')

    assert response.json() == {'message': 'Customer CU-0099 not found.'}
    assert customers_file.read_text() == before
