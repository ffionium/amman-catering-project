import json
from datetime import UTC, datetime, timedelta

import pytest


def saved_jobs(path):
    return json.loads(path.read_text())


### load_jobs / find_job ###


def test_load_jobs_returns_empty_list_when_file_missing(jobs_file, jobs_module):
    assert not jobs_file.exists()

    assert jobs_module.load_jobs() == []


def test_load_jobs_returns_empty_list_when_file_empty(jobs_file, jobs_module):
    jobs_file.write_text('')

    assert jobs_module.load_jobs() == []


def test_find_job_returns_matching_job(seeded_jobs, jobs_module):
    assert jobs_module.find_job('JB-0002') == seeded_jobs[1]


def test_find_job_returns_none_when_id_missing(seeded_jobs, jobs_module):
    assert jobs_module.find_job('JB-0099') is None


### Schema: stored records must match the Job model ###


def test_sample_jobs_match_the_job_model(sample_jobs, jobs_module):
    for record in sample_jobs:
        jobs_module.Job.model_validate(record)


def test_real_jobs_data_matches_the_job_model(jobs_module):
    for record in jobs_module.load_jobs():
        jobs_module.Job.model_validate(record)


def test_real_jobs_data_lookups_point_at_existing_records(
    accounts_module, customers_module, jobs_module
):
    account_ids = {a['id'] for a in accounts_module.load_accounts()}
    customers = {c['id']: c for c in customers_module.load_customers()}

    for job in jobs_module.load_jobs():
        assert job['company_account'] in account_ids
        assert job['customer'] in customers
        assert customers[job['customer']]['company_account'] == job['company_account']


### GET /jobs/{job_id} ###


def test_read_job_found(client, seeded_jobs):
    response = client.get('/jobs/JB-0001')

    assert response.status_code == 200
    assert response.json()['job'] == seeded_jobs[0]


def test_read_job_not_found(client, seeded_jobs):
    response = client.get('/jobs/JB-0099')

    assert response.json() == {'message': 'Job JB-0099 not found.'}


@pytest.mark.parametrize('bad_id', ['abc', '1', 'CA-0001', 'JB-1'])
def test_read_job_rejects_badly_formatted_id(client, seeded_jobs, bad_id):
    assert client.get(f'/jobs/{bad_id}').status_code == 422


### POST /jobs ###


def test_create_job_in_missing_file_gets_id_jb_0001(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    response = client.post('/jobs', json=new_job_payload)

    assert response.json() == {'message': 'Job created successfully'}
    assert saved_jobs(jobs_file) == [{**new_job_payload, 'id': 'JB-0001'}]


def test_create_job_gets_next_id_after_highest(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs, new_job_payload
):
    client.post('/jobs', json=new_job_payload)

    saved = saved_jobs(jobs_file)
    assert saved[:2] == seeded_jobs
    assert saved[2] == {**new_job_payload, 'id': 'JB-0003'}


def test_create_job_id_uses_highest_id_not_count(
    client, seeded_accounts, seeded_customers, jobs_file, sample_jobs, new_job_payload
):
    # JB-0001 was deleted: the next id must not reuse JB-0002
    jobs_file.write_text(json.dumps([sample_jobs[1]]))

    client.post('/jobs', json=new_job_payload)

    assert saved_jobs(jobs_file)[-1]['id'] == 'JB-0003'


def test_create_job_applies_defaults_for_optional_fields(
    client, seeded_accounts, seeded_customers, jobs_file
):
    payload = {
        'name': 'Minimal job',
        'company_account': 'CA-0001',
        'customer': 'CU-0001',
        'cost': '10.00',
    }
    before = datetime.now(UTC)

    client.post('/jobs', json=payload)

    saved = saved_jobs(jobs_file)[0]
    assert saved['details'] == ''
    assert saved['completion_date'] is None
    # request_date defaults to the time the job is created
    request_date = datetime.fromisoformat(saved['request_date'])
    assert before - timedelta(seconds=1) <= request_date <= datetime.now(UTC)


def test_create_job_stores_cost_as_two_decimal_place_string(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    new_job_payload['cost'] = 99.5

    client.post('/jobs', json=new_job_payload)

    assert saved_jobs(jobs_file)[0]['cost'] == '99.50'


@pytest.mark.parametrize(
    'missing_field', ['name', 'company_account', 'customer', 'cost']
)
def test_create_job_requires_mandatory_fields(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload, missing_field
):
    del new_job_payload[missing_field]

    response = client.post('/jobs', json=new_job_payload)

    assert response.status_code == 422
    assert not jobs_file.exists()


@pytest.mark.parametrize('bad_cost', ['cheap', '-1.00', '10.999'])
def test_create_job_rejects_bad_cost(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload, bad_cost
):
    new_job_payload['cost'] = bad_cost

    response = client.post('/jobs', json=new_job_payload)

    assert response.status_code == 422
    assert not jobs_file.exists()


@pytest.mark.parametrize('bad_date', ['not a date', '2026-12-10T10:00:00'])
def test_create_job_rejects_bad_or_timezone_less_request_date(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload, bad_date
):
    new_job_payload['request_date'] = bad_date

    response = client.post('/jobs', json=new_job_payload)

    assert response.status_code == 422
    assert not jobs_file.exists()


def test_create_job_rejects_completion_date_before_request_date(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    new_job_payload['completion_date'] = '2026-12-09T10:00:00Z'

    response = client.post('/jobs', json=new_job_payload)

    assert response.status_code == 422
    assert not jobs_file.exists()


def test_create_job_allows_a_completion_date(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    new_job_payload['completion_date'] = '2026-12-11T10:00:00Z'

    client.post('/jobs', json=new_job_payload)

    assert saved_jobs(jobs_file)[0]['completion_date'] == '2026-12-11T10:00:00Z'


def test_create_job_requires_an_existing_company_account(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    new_job_payload['company_account'] = 'CA-0099'

    response = client.post('/jobs', json=new_job_payload)

    assert response.json() == {
        'message': 'Unable to create Job. Company Account CA-0099 not found.'
    }
    assert not jobs_file.exists()


def test_create_job_requires_an_existing_customer(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    new_job_payload['customer'] = 'CU-0099'

    response = client.post('/jobs', json=new_job_payload)

    assert response.json() == {
        'message': 'Unable to create Job. Customer CU-0099 not found.'
    }
    assert not jobs_file.exists()


def test_create_job_requires_customer_to_belong_to_the_company_account(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    # CU-0002 belongs to CA-0002, not CA-0001
    new_job_payload['customer'] = 'CU-0002'

    response = client.post('/jobs', json=new_job_payload)

    assert response.json() == {
        'message': 'Unable to create Job. Customer CU-0002 does not belong to Company Account CA-0001.'
    }
    assert not jobs_file.exists()


@pytest.mark.parametrize('field', ['company_account', 'customer'])
def test_create_job_rejects_lookups_that_are_not_ids(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload, field
):
    new_job_payload[field] = 'Amman Catering'

    response = client.post('/jobs', json=new_job_payload)

    assert response.status_code == 422
    assert not jobs_file.exists()


def test_create_job_reports_corrupt_file_and_leaves_it_alone(
    client, seeded_accounts, seeded_customers, jobs_file, new_job_payload
):
    corrupt = '{not valid json'
    jobs_file.write_text(corrupt)

    response = client.post('/jobs', json=new_job_payload)

    assert response.json()['message'].startswith('Error: unable to create job')
    assert jobs_file.read_text() == corrupt


### PATCH /jobs/{job_id} ###


def test_update_job_changes_fields(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    changes = {'name': 'Renamed job', 'cost': 99.5, 'details': 'New details'}

    response = client.patch('/jobs/JB-0001', json=changes)

    assert response.json() == {'message': 'Job JB-0001 has now been updated.'}
    saved = saved_jobs(jobs_file)
    assert saved[0] == {**seeded_jobs[0], **changes, 'cost': '99.50'}
    assert saved[1] == seeded_jobs[1]


def test_update_job_sets_completion_date(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    client.patch('/jobs/JB-0002', json={'completion_date': '2026-12-06T12:00:00Z'})

    assert saved_jobs(jobs_file)[1]['completion_date'] == '2026-12-06T12:00:00Z'


def test_update_job_can_clear_completion_date(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    client.patch('/jobs/JB-0001', json={'completion_date': None})

    assert saved_jobs(jobs_file)[0]['completion_date'] is None


def test_update_job_rejects_completion_date_before_request_date(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    response = client.patch(
        '/jobs/JB-0002', json={'completion_date': '2026-12-01T12:00:00Z'}
    )

    assert 'Unable to update Job JB-0002' in response.json()['message']
    assert jobs_file.read_text() == before


def test_update_job_not_found_leaves_file_unchanged(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    response = client.patch('/jobs/JB-0099', json={'name': 'Nobody'})

    assert response.json() == {'message': 'Job JB-0099 not found.'}
    assert jobs_file.read_text() == before


@pytest.mark.parametrize('bad_field', ['bogus', 'id', 'completed', 'account'])
def test_update_job_rejects_unknown_field(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs, bad_field
):
    before = jobs_file.read_text()

    response = client.patch('/jobs/JB-0001', json={bad_field: 'x'})

    assert 'Unable to update Job JB-0001' in response.json()['message']
    assert jobs_file.read_text() == before


def test_update_job_with_a_bad_field_saves_nothing(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    client.patch('/jobs/JB-0001', json={'name': 'Half Saved', 'bogus': 1})

    assert jobs_file.read_text() == before


def test_update_job_rejects_negative_cost(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    response = client.patch('/jobs/JB-0001', json={'cost': '-5.00'})

    assert 'Unable to update Job JB-0001' in response.json()['message']
    assert jobs_file.read_text() == before


def test_update_job_can_move_to_another_customer_of_the_same_account(
    client, seeded_accounts, seeded_customers, customers_file, jobs_file, seeded_jobs
):
    # add a second customer to CA-0001
    customers = json.loads(customers_file.read_text())
    customers.append({**customers[0], 'name': 'Other Person', 'id': 'CU-0003'})
    customers_file.write_text(json.dumps(customers))

    response = client.patch('/jobs/JB-0001', json={'customer': 'CU-0003'})

    assert response.json() == {'message': 'Job JB-0001 has now been updated.'}
    assert saved_jobs(jobs_file)[0]['customer'] == 'CU-0003'


def test_update_job_rejects_customer_from_a_different_company_account(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    response = client.patch('/jobs/JB-0001', json={'customer': 'CU-0002'})

    assert response.json() == {
        'message': 'Unable to update Job JB-0001. Customer CU-0002 does not belong to Company Account CA-0001.'
    }
    assert jobs_file.read_text() == before


def test_update_job_rejects_company_account_change_that_leaves_customer_behind(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    before = jobs_file.read_text()

    response = client.patch('/jobs/JB-0001', json={'company_account': 'CA-0002'})

    assert 'does not belong to Company Account CA-0002' in response.json()['message']
    assert jobs_file.read_text() == before


def test_update_job_can_change_company_account_and_customer_together(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    response = client.patch(
        '/jobs/JB-0001', json={'company_account': 'CA-0002', 'customer': 'CU-0002'}
    )

    assert response.json() == {'message': 'Job JB-0001 has now been updated.'}
    saved = saved_jobs(jobs_file)[0]
    assert (saved['company_account'], saved['customer']) == ('CA-0002', 'CU-0002')


def test_update_job_rejects_company_account_that_does_not_exist(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    response = client.patch('/jobs/JB-0001', json={'company_account': 'CA-0099'})

    assert 'Company Account CA-0099 not found' in response.json()['message']


def test_update_job_rejects_customer_that_does_not_exist(
    client, seeded_accounts, seeded_customers, jobs_file, seeded_jobs
):
    response = client.patch('/jobs/JB-0001', json={'customer': 'CU-0099'})

    assert 'Customer CU-0099 not found' in response.json()['message']


def test_update_job_does_not_recheck_lookups_when_they_are_unchanged(
    client, jobs_file, seeded_jobs
):
    # no accounts or customers exist in this test, but they are not being changed
    response = client.patch('/jobs/JB-0001', json={'name': 'Still fine'})

    assert response.json() == {'message': 'Job JB-0001 has now been updated.'}


def test_update_job_rejects_non_object_body(client, seeded_jobs):
    response = client.patch('/jobs/JB-0001', json=['name'])

    assert response.status_code == 422


### DELETE /jobs/{job_id} ###


def test_delete_job_removes_only_that_job(client, jobs_file, seeded_jobs):
    response = client.delete('/jobs/JB-0001')

    assert response.json() == {'message': 'Job JB-0001 has now been deleted.'}
    assert saved_jobs(jobs_file) == [seeded_jobs[1]]


def test_delete_job_not_found_leaves_file_unchanged(client, jobs_file, seeded_jobs):
    before = jobs_file.read_text()

    response = client.delete('/jobs/JB-0099')

    assert response.json() == {'message': 'Job JB-0099 not found.'}
    assert jobs_file.read_text() == before


def test_delete_job_twice_second_time_is_not_found(client, jobs_file, seeded_jobs):
    client.delete('/jobs/JB-0001')

    response = client.delete('/jobs/JB-0001')

    assert response.json() == {'message': 'Job JB-0001 not found.'}
