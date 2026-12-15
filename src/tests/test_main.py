import json

import pytest


def saved_accounts(path):
    return json.loads(path.read_text())


### Basic routes ###


def test_welcome_message(client):
    response = client.get('/amman-catering-equipment')

    assert response.status_code == 200
    assert response.json() == {'message': 'Croeso i Amman Catering!'}


### load_accounts ###


def test_load_accounts_returns_empty_list_when_file_missing(
    accounts_file, accounts_module
):
    assert not accounts_file.exists()

    assert accounts_module.load_accounts() == []


def test_load_accounts_returns_empty_list_when_file_empty(
    accounts_file, accounts_module
):
    accounts_file.write_text('')

    assert accounts_module.load_accounts() == []


def test_load_accounts_returns_saved_accounts(seeded_accounts, accounts_module):
    assert accounts_module.load_accounts() == seeded_accounts


def test_load_accounts_raises_on_invalid_json(accounts_file, accounts_module):
    accounts_file.write_text("{'name': 'single quotes are not JSON'}")

    with pytest.raises(json.JSONDecodeError):
        accounts_module.load_accounts()


### find_account ###


def test_find_account_returns_matching_account(seeded_accounts, accounts_module):
    assert accounts_module.find_account('CA-0002') == seeded_accounts[1]


def test_find_account_returns_none_when_id_missing(seeded_accounts, accounts_module):
    assert accounts_module.find_account('CA-0099') is None


def test_find_account_returns_none_when_no_accounts(accounts_file, accounts_module):
    assert accounts_module.find_account('CA-0001') is None


### Schema: stored records must match the Account model ###


def test_sample_accounts_match_the_account_model(sample_accounts, accounts_module):
    for record in sample_accounts:
        assert accounts_module.CompanyAccount.model_validate(record).id == record['id']


def test_real_accounts_data_matches_the_account_model(accounts_module):
    for record in accounts_module.load_accounts():
        accounts_module.CompanyAccount.model_validate(record)


### GET /company-accounts/{account_id} ###


def test_read_account_found(client, seeded_accounts):
    response = client.get('/company-accounts/CA-0001')

    assert response.status_code == 200
    body = response.json()
    assert body['account'] == seeded_accounts[0]
    assert 'Account CA-0001' in body['message']


def test_read_account_not_found(client, seeded_accounts):
    response = client.get('/company-accounts/CA-0099')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account CA-0099 not found.'}


@pytest.mark.parametrize('bad_id', ['abc', '1', 'CU-0001', 'CA-1'])
def test_read_account_rejects_badly_formatted_id(client, seeded_accounts, bad_id):
    response = client.get(f'/company-accounts/{bad_id}')

    assert response.status_code == 422


### POST /company-accounts ###


def test_create_account_in_missing_file_gets_id_ca_0001(
    client, accounts_file, new_account_payload
):
    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 200
    assert response.json() == {'message': 'Account created successfully'}
    assert saved_accounts(accounts_file) == [{**new_account_payload, 'id': 'CA-0001'}]


def test_create_account_gets_next_id_after_highest(
    client, accounts_file, seeded_accounts, new_account_payload
):
    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 200
    saved = saved_accounts(accounts_file)
    assert len(saved) == 3
    assert saved[:2] == seeded_accounts
    assert saved[2] == {**new_account_payload, 'id': 'CA-0003'}


def test_create_account_id_uses_highest_id_not_count(
    client, accounts_file, sample_accounts, new_account_payload
):
    # ids CA-0001 and CA-0002 existed, CA-0001 was deleted: next id must not reuse CA-0002
    remaining = [sample_accounts[1]]
    accounts_file.write_text(json.dumps(remaining))

    client.post('/company-accounts', json=new_account_payload)

    assert saved_accounts(accounts_file)[-1]['id'] == 'CA-0003'


def test_create_account_applies_defaults_for_optional_fields(client, accounts_file):
    payload = {
        'name': 'Minimal Catering',
        'address': '2 Test Street',
        'company_account_contact_number': '01111111111',
    }

    response = client.post('/company-accounts', json=payload)

    assert response.status_code == 200
    assert saved_accounts(accounts_file) == [
        {
            **payload,
            'main_contact': None,
            'credit': '0.00',
            'company_account_contact_email': '',
            'id': 'CA-0001',
        }
    ]


def test_create_account_stores_credit_as_two_decimal_place_string(
    client, accounts_file, new_account_payload
):
    new_account_payload['credit'] = 250.5

    client.post('/company-accounts', json=new_account_payload)

    assert saved_accounts(accounts_file)[0]['credit'] == '250.50'


@pytest.mark.parametrize(
    'missing_field', ['name', 'address', 'company_account_contact_number']
)
def test_create_account_requires_mandatory_fields(
    client, accounts_file, new_account_payload, missing_field
):
    del new_account_payload[missing_field]

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_rejects_wrong_field_type(
    client, accounts_file, new_account_payload
):
    new_account_payload['credit'] = 'lots'

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_rejects_more_than_two_decimal_places(
    client, accounts_file, new_account_payload
):
    new_account_payload['credit'] = '10.999'

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


@pytest.mark.parametrize(
    'bad_number',
    ['01269 822833', '01269-822833', '+441269822833', 'abc', '12a45', '', 1269822833],
)
def test_create_account_rejects_contact_number_that_is_not_only_digits(
    client, accounts_file, new_account_payload, bad_number
):
    new_account_payload['company_account_contact_number'] = bad_number

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_keeps_leading_zero_in_contact_number(
    client, accounts_file, new_account_payload
):
    new_account_payload['company_account_contact_number'] = '00123'

    client.post('/company-accounts', json=new_account_payload)

    assert saved_accounts(accounts_file)[0]['company_account_contact_number'] == '00123'


def test_create_account_rejects_the_old_field_names(
    client, accounts_file, new_account_payload
):
    # 'contact_phone' was renamed to 'company_account_contact_number'
    new_account_payload['contact_phone'] = new_account_payload.pop(
        'company_account_contact_number'
    )

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_with_existing_main_contact(
    client, accounts_file, seeded_customers, new_account_payload
):
    new_account_payload['main_contact'] = 'CU-0002'

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.json() == {'message': 'Account created successfully'}
    assert saved_accounts(accounts_file)[0]['main_contact'] == 'CU-0002'


def test_create_account_rejects_main_contact_that_does_not_exist(
    client, accounts_file, seeded_customers, new_account_payload
):
    new_account_payload['main_contact'] = 'CU-0099'

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.json() == {'message': "Account's Main Contact CU-0099 not found."}
    assert not accounts_file.exists()


def test_create_account_rejects_main_contact_that_is_not_an_id(
    client, accounts_file, new_account_payload
):
    new_account_payload['main_contact'] = 'David Rees'

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_does_not_accept_jobs(
    client, accounts_file, new_account_payload
):
    # Jobs link to an Account through Job.company_account, so Account has no 'jobs' field
    new_account_payload['jobs'] = ['JB-0001']

    client.post('/company-accounts', json=new_account_payload)

    assert 'jobs' not in saved_accounts(accounts_file)[0]


def test_create_account_reports_corrupt_file_and_leaves_it_alone(
    client, accounts_file, new_account_payload
):
    corrupt = '{not valid json'
    accounts_file.write_text(corrupt)

    response = client.post('/company-accounts', json=new_account_payload)

    assert response.status_code == 200
    assert response.json()['message'].startswith('Error: unable to create account')
    assert accounts_file.read_text() == corrupt


### DELETE /company-accounts/{account_id} ###


def test_delete_account_removes_only_that_account(
    client, accounts_file, seeded_accounts
):
    response = client.delete('/company-accounts/CA-0001')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account CA-0001 has now been deleted.'}
    assert saved_accounts(accounts_file) == [seeded_accounts[1]]


def test_delete_account_can_remove_last_account(client, accounts_file, seeded_accounts):
    response = client.delete('/company-accounts/CA-0002')

    assert response.status_code == 200
    assert saved_accounts(accounts_file) == [seeded_accounts[0]]


def test_delete_account_not_found_leaves_file_unchanged(
    client, accounts_file, seeded_accounts
):
    before = accounts_file.read_text()

    response = client.delete('/company-accounts/CA-0099')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account CA-0099 not found.'}
    assert accounts_file.read_text() == before


def test_delete_account_twice_second_time_is_not_found(
    client, accounts_file, seeded_accounts
):
    client.delete('/company-accounts/CA-0001')

    response = client.delete('/company-accounts/CA-0001')

    assert response.json() == {'message': 'Account CA-0001 not found.'}


### PATCH /company-accounts/{account_id} ###


def test_update_account_changes_single_field(client, accounts_file, seeded_accounts):
    response = client.patch('/company-accounts/CA-0001', json={'credit': 250.5})

    assert response.status_code == 200
    assert response.json() == {'message': 'Account CA-0001 has now been updated.'}
    saved = saved_accounts(accounts_file)
    assert saved[0] == {**seeded_accounts[0], 'credit': '250.50'}
    assert saved[1] == seeded_accounts[1]


def test_update_account_changes_multiple_fields(client, accounts_file, seeded_accounts):
    changes = {'name': 'Renamed Catering', 'company_account_contact_number': '0000'}

    response = client.patch('/company-accounts/CA-0002', json=changes)

    assert response.status_code == 200
    saved = saved_accounts(accounts_file)
    assert saved[1] == {**seeded_accounts[1], **changes}
    assert saved[0] == seeded_accounts[0]


def test_update_account_only_touches_the_matching_account(
    client, accounts_file, seeded_accounts
):
    # the matching account is not the first one in the file
    client.patch('/company-accounts/CA-0002', json={'name': 'Second Only'})

    saved = saved_accounts(accounts_file)
    assert saved[0]['name'] == 'Amman Catering'
    assert saved[1]['name'] == 'Second Only'


def test_update_account_not_found_leaves_file_unchanged(
    client, accounts_file, seeded_accounts
):
    before = accounts_file.read_text()

    response = client.patch('/company-accounts/CA-0099', json={'name': 'Nobody'})

    assert response.status_code == 200
    assert response.json() == {'message': 'Account CA-0099 not found.'}
    assert accounts_file.read_text() == before


@pytest.mark.parametrize('bad_field', ['bogus', 'jobs', 'contact_phone'])
def test_update_account_rejects_unknown_field(
    client, accounts_file, seeded_accounts, bad_field
):
    before = accounts_file.read_text()

    response = client.patch('/company-accounts/CA-0001', json={bad_field: 'value'})

    assert response.status_code == 200
    assert 'Unable to update Account CA-0001' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_with_a_bad_field_saves_nothing(
    client, accounts_file, seeded_accounts
):
    # a valid field sent alongside an invalid one must not be partly saved
    before = accounts_file.read_text()

    response = client.patch(
        '/company-accounts/CA-0001', json={'name': 'Half Saved', 'bogus': 1}
    )

    assert 'Unable to update Account CA-0001' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_cannot_change_id(client, accounts_file, seeded_accounts):
    before = accounts_file.read_text()

    response = client.patch('/company-accounts/CA-0001', json={'id': 'CA-0050'})

    assert 'Unable to update Account CA-0001' in response.json()['message']
    assert accounts_file.read_text() == before


@pytest.mark.parametrize('bad_number', ['01269 822833', 'abc', '', 12345])
def test_update_account_rejects_contact_number_that_is_not_only_digits(
    client, accounts_file, seeded_accounts, bad_number
):
    before = accounts_file.read_text()

    response = client.patch(
        '/company-accounts/CA-0001', json={'company_account_contact_number': bad_number}
    )

    assert 'Unable to update Account CA-0001' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_sets_main_contact_to_existing_customer(
    client, accounts_file, seeded_accounts, seeded_customers
):
    response = client.patch(
        '/company-accounts/CA-0002', json={'main_contact': 'CU-0002'}
    )

    assert response.json() == {'message': 'Account CA-0002 has now been updated.'}
    assert saved_accounts(accounts_file)[1]['main_contact'] == 'CU-0002'


def test_update_account_can_clear_main_contact(
    client, accounts_file, seeded_accounts, seeded_customers
):
    client.patch('/company-accounts/CA-0001', json={'main_contact': None})

    assert saved_accounts(accounts_file)[0]['main_contact'] is None


def test_update_account_rejects_main_contact_that_does_not_exist(
    client, accounts_file, seeded_accounts, seeded_customers
):
    before = accounts_file.read_text()

    response = client.patch(
        '/company-accounts/CA-0002', json={'main_contact': 'CU-0099'}
    )

    assert 'Unable to update Account CA-0002' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_rejects_non_object_body(client, seeded_accounts):
    response = client.patch('/company-accounts/CA-0001', json=['name', 'credit'])

    assert response.status_code == 422
