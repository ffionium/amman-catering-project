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


def test_load_accounts_returns_empty_list_when_file_missing(accounts_file, main_module):
    assert not accounts_file.exists()

    assert main_module.load_accounts() == []


def test_load_accounts_returns_empty_list_when_file_empty(accounts_file, main_module):
    accounts_file.write_text('')

    assert main_module.load_accounts() == []


def test_load_accounts_returns_saved_accounts(seeded_accounts, main_module):
    assert main_module.load_accounts() == seeded_accounts


def test_load_accounts_raises_on_invalid_json(accounts_file, main_module):
    accounts_file.write_text("{'name': 'single quotes are not JSON'}")

    with pytest.raises(json.JSONDecodeError):
        main_module.load_accounts()


### find_account ###


def test_find_account_returns_matching_account(seeded_accounts, main_module):
    assert main_module.find_account(2) == seeded_accounts[1]


def test_find_account_returns_none_when_id_missing(seeded_accounts, main_module):
    assert main_module.find_account(99) is None


def test_find_account_returns_none_when_no_accounts(accounts_file, main_module):
    assert main_module.find_account(1) is None


### GET /accounts/{account_id} ###


def test_read_account_found(client, seeded_accounts):
    response = client.get('/accounts/1')

    assert response.status_code == 200
    body = response.json()
    assert body['account'] == seeded_accounts[0]
    assert 'Account 1' in body['message']


def test_read_account_not_found(client, seeded_accounts):
    response = client.get('/accounts/99')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account 99 not found.'}


def test_read_account_rejects_non_integer_id(client, seeded_accounts):
    response = client.get('/accounts/abc')

    assert response.status_code == 422


### POST /accounts ###


def test_create_account_in_missing_file_gets_id_1(
    client, accounts_file, new_account_payload
):
    response = client.post('/accounts', json=new_account_payload)

    assert response.status_code == 200
    assert response.json() == {'message': 'Account created successfully'}
    assert saved_accounts(accounts_file) == [{**new_account_payload, 'id': 1}]


def test_create_account_gets_next_id_after_highest(
    client, accounts_file, seeded_accounts, new_account_payload
):
    response = client.post('/accounts', json=new_account_payload)

    assert response.status_code == 200
    saved = saved_accounts(accounts_file)
    assert len(saved) == 3
    assert saved[:2] == seeded_accounts
    assert saved[2] == {**new_account_payload, 'id': 3}


def test_create_account_id_uses_highest_id_not_count(
    client, accounts_file, sample_accounts, new_account_payload
):
    # ids 1 and 2 existed, id 1 was deleted: next id must not reuse 2
    remaining = [sample_accounts[1]]
    accounts_file.write_text(json.dumps(remaining))

    client.post('/accounts', json=new_account_payload)

    assert saved_accounts(accounts_file)[-1]['id'] == 3


def test_create_account_applies_defaults_for_optional_fields(client, accounts_file):
    payload = {
        'name': 'Minimal Catering',
        'address': '2 Test Street',
        'main_contact': 'Min Imal',
        'contact_phone': '01111 111111',
    }

    response = client.post('/accounts', json=payload)

    assert response.status_code == 200
    assert saved_accounts(accounts_file) == [
        {
            **payload,
            'credit': 0.0,
            'jobs': [],
            'contact_email': '',
            'id': 1,
        }
    ]


@pytest.mark.parametrize(
    'missing_field', ['name', 'address', 'main_contact', 'contact_phone']
)
def test_create_account_requires_mandatory_fields(
    client, accounts_file, new_account_payload, missing_field
):
    del new_account_payload[missing_field]

    response = client.post('/accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_rejects_wrong_field_type(
    client, accounts_file, new_account_payload
):
    new_account_payload['credit'] = 'lots'

    response = client.post('/accounts', json=new_account_payload)

    assert response.status_code == 422
    assert not accounts_file.exists()


def test_create_account_reports_corrupt_file_and_leaves_it_alone(
    client, accounts_file, new_account_payload
):
    corrupt = '{not valid json'
    accounts_file.write_text(corrupt)

    response = client.post('/accounts', json=new_account_payload)

    assert response.status_code == 200
    assert response.json()['message'].startswith('Error: unable to create account')
    assert accounts_file.read_text() == corrupt


### DELETE /accounts/{account_id} ###


def test_delete_account_removes_only_that_account(
    client, accounts_file, seeded_accounts
):
    response = client.delete('/accounts/1')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account 1 has now been deleted.'}
    assert saved_accounts(accounts_file) == [seeded_accounts[1]]


def test_delete_account_can_remove_last_account(client, accounts_file, seeded_accounts):
    response = client.delete('/accounts/2')

    assert response.status_code == 200
    assert saved_accounts(accounts_file) == [seeded_accounts[0]]


def test_delete_account_not_found_leaves_file_unchanged(
    client, accounts_file, seeded_accounts
):
    before = accounts_file.read_text()

    response = client.delete('/accounts/99')

    assert response.status_code == 200
    assert response.json() == {'message': 'Account 99 not found.'}
    assert accounts_file.read_text() == before


def test_delete_account_twice_second_time_is_not_found(
    client, accounts_file, seeded_accounts
):
    client.delete('/accounts/1')

    response = client.delete('/accounts/1')

    assert response.json() == {'message': 'Account 1 not found.'}


### PATCH /accounts/{account_id} ###


def test_update_account_changes_single_field(client, accounts_file, seeded_accounts):
    response = client.patch('/accounts/1', json={'credit': 250.5})

    assert response.status_code == 200
    assert response.json() == {'message': 'Account 1 has now been updated.'}
    saved = saved_accounts(accounts_file)
    assert saved[0] == {**seeded_accounts[0], 'credit': 250.5}
    assert saved[1] == seeded_accounts[1]


def test_update_account_changes_multiple_fields(client, accounts_file, seeded_accounts):
    changes = {'name': 'Renamed Catering', 'jobs': ['0009'], 'contact_phone': '0000'}

    response = client.patch('/accounts/2', json=changes)

    assert response.status_code == 200
    saved = saved_accounts(accounts_file)
    assert saved[1] == {**seeded_accounts[1], **changes}
    assert saved[0] == seeded_accounts[0]


def test_update_account_only_touches_the_matching_account(
    client, accounts_file, seeded_accounts
):
    # the matching account is not the first one in the file
    client.patch('/accounts/2', json={'name': 'Second Only'})

    saved = saved_accounts(accounts_file)
    assert saved[0]['name'] == 'Amman Catering'
    assert saved[1]['name'] == 'Second Only'


def test_update_account_not_found_leaves_file_unchanged(
    client, accounts_file, seeded_accounts
):
    before = accounts_file.read_text()

    response = client.patch('/accounts/99', json={'name': 'Nobody'})

    assert response.status_code == 200
    assert response.json() == {'message': 'Account 99 not found.'}
    assert accounts_file.read_text() == before


def test_update_account_rejects_unknown_field(client, accounts_file, seeded_accounts):
    before = accounts_file.read_text()

    response = client.patch('/accounts/1', json={'bogus': 'value'})

    assert response.status_code == 200
    assert 'Unable to update Account 1' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_with_a_bad_field_saves_nothing(
    client, accounts_file, seeded_accounts
):
    # a valid field sent alongside an invalid one must not be partly saved
    before = accounts_file.read_text()

    response = client.patch('/accounts/1', json={'name': 'Half Saved', 'bogus': 1})

    assert 'Unable to update Account 1' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_cannot_change_id(client, accounts_file, seeded_accounts):
    before = accounts_file.read_text()

    response = client.patch('/accounts/1', json={'id': 50})

    assert 'Unable to update Account 1' in response.json()['message']
    assert accounts_file.read_text() == before


def test_update_account_rejects_non_object_body(client, seeded_accounts):
    response = client.patch('/accounts/1', json=['name', 'credit'])

    assert response.status_code == 422
