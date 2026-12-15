import json

import pytest


def saved_staff(path):
    return json.loads(path.read_text())


### load_staff / find_staff_member ###


def test_load_staff_returns_empty_list_when_file_missing(staff_file, staff_module):
    assert not staff_file.exists()

    assert staff_module.load_staff() == []


def test_load_staff_returns_empty_list_when_file_empty(staff_file, staff_module):
    staff_file.write_text('')

    assert staff_module.load_staff() == []


def test_find_staff_member_returns_matching_staff_member(seeded_staff, staff_module):
    assert staff_module.find_staff_member('AC-0002') == seeded_staff[1]


def test_find_staff_member_returns_none_when_id_missing(seeded_staff, staff_module):
    assert staff_module.find_staff_member('AC-0099') is None


### Schema: stored records must match the AmmanCateringStaff model ###


def test_sample_staff_match_the_staff_model(sample_staff, staff_module):
    for record in sample_staff:
        staff_module.AmmanCateringStaff.model_validate(record)


def test_real_staff_data_matches_the_staff_model(staff_module):
    for record in staff_module.load_staff():
        staff_module.AmmanCateringStaff.model_validate(record)


### GET /amman-catering-staff/{staff_id} ###


def test_read_staff_member_found(client, seeded_staff):
    response = client.get('/amman-catering-staff/AC-0001')

    assert response.status_code == 200
    assert response.json()['staff_member'] == seeded_staff[0]


def test_read_staff_member_not_found(client, seeded_staff):
    response = client.get('/amman-catering-staff/AC-0099')

    assert response.json() == {'message': 'Staff member AC-0099 not found.'}


@pytest.mark.parametrize('bad_id', ['abc', '1', 'CU-0001', 'AC-1'])
def test_read_staff_member_rejects_badly_formatted_id(client, seeded_staff, bad_id):
    assert client.get(f'/amman-catering-staff/{bad_id}').status_code == 422


### POST /amman-catering-staff ###


def test_create_staff_member_in_missing_file_gets_id_ac_0001(
    client, staff_file, new_staff_payload
):
    response = client.post('/amman-catering-staff', json=new_staff_payload)

    assert response.json() == {'message': 'Staff member created successfully'}
    assert saved_staff(staff_file) == [{**new_staff_payload, 'id': 'AC-0001'}]


def test_create_staff_member_gets_next_id_after_highest(
    client, staff_file, seeded_staff, new_staff_payload
):
    client.post('/amman-catering-staff', json=new_staff_payload)

    saved = saved_staff(staff_file)
    assert saved[:2] == seeded_staff
    assert saved[2] == {**new_staff_payload, 'id': 'AC-0003'}


def test_create_staff_member_id_uses_highest_id_not_count(
    client, staff_file, sample_staff, new_staff_payload
):
    # AC-0001 was deleted: the next id must not reuse AC-0002
    staff_file.write_text(json.dumps([sample_staff[1]]))

    client.post('/amman-catering-staff', json=new_staff_payload)

    assert saved_staff(staff_file)[-1]['id'] == 'AC-0003'


def test_create_staff_member_applies_default_for_optional_email(client, staff_file):
    payload = {
        'name': 'No Email',
        'role': 'Cleaner',
        'staff_contact_number': '07700900004',
    }

    client.post('/amman-catering-staff', json=payload)

    assert saved_staff(staff_file) == [
        {**payload, 'staff_contact_email': '', 'id': 'AC-0001'}
    ]


@pytest.mark.parametrize('missing_field', ['name', 'role', 'staff_contact_number'])
def test_create_staff_member_requires_mandatory_fields(
    client, staff_file, new_staff_payload, missing_field
):
    del new_staff_payload[missing_field]

    response = client.post('/amman-catering-staff', json=new_staff_payload)

    assert response.status_code == 422
    assert not staff_file.exists()


@pytest.mark.parametrize(
    'bad_number',
    ['07700 900123', '07700-900123', '+447700900123', 'abc', '', 7700900123],
)
def test_create_staff_member_rejects_contact_number_that_is_not_only_digits(
    client, staff_file, new_staff_payload, bad_number
):
    new_staff_payload['staff_contact_number'] = bad_number

    response = client.post('/amman-catering-staff', json=new_staff_payload)

    assert response.status_code == 422
    assert not staff_file.exists()


def test_create_staff_member_keeps_leading_zero_in_contact_number(
    client, staff_file, new_staff_payload
):
    new_staff_payload['staff_contact_number'] = '00123'

    client.post('/amman-catering-staff', json=new_staff_payload)

    assert saved_staff(staff_file)[0]['staff_contact_number'] == '00123'


def test_create_staff_member_reports_corrupt_file_and_leaves_it_alone(
    client, staff_file, new_staff_payload
):
    corrupt = '{not valid json'
    staff_file.write_text(corrupt)

    response = client.post('/amman-catering-staff', json=new_staff_payload)

    assert response.json()['message'].startswith('Error: unable to create staff member')
    assert staff_file.read_text() == corrupt


### PATCH /amman-catering-staff/{staff_id} ###


def test_update_staff_member_changes_fields(client, staff_file, seeded_staff):
    changes = {'role': 'Sous chef', 'staff_contact_number': '0000'}

    response = client.patch('/amman-catering-staff/AC-0001', json=changes)

    assert response.json() == {'message': 'Staff member AC-0001 has now been updated.'}
    saved = saved_staff(staff_file)
    assert saved[0] == {**seeded_staff[0], **changes}
    assert saved[1] == seeded_staff[1]


def test_update_staff_member_only_touches_the_matching_staff_member(
    client, staff_file, seeded_staff
):
    client.patch('/amman-catering-staff/AC-0002', json={'name': 'Second Only'})

    saved = saved_staff(staff_file)
    assert saved[0]['name'] == 'Megan Davies'
    assert saved[1]['name'] == 'Second Only'


def test_update_staff_member_not_found_leaves_file_unchanged(
    client, staff_file, seeded_staff
):
    before = staff_file.read_text()

    response = client.patch('/amman-catering-staff/AC-0099', json={'name': 'Nobody'})

    assert response.json() == {'message': 'Staff member AC-0099 not found.'}
    assert staff_file.read_text() == before


@pytest.mark.parametrize('bad_field', ['bogus', 'id', 'contact_phone'])
def test_update_staff_member_rejects_unknown_field(
    client, staff_file, seeded_staff, bad_field
):
    before = staff_file.read_text()

    response = client.patch('/amman-catering-staff/AC-0001', json={bad_field: 'x'})

    assert 'Unable to update Staff member AC-0001' in response.json()['message']
    assert staff_file.read_text() == before


def test_update_staff_member_with_a_bad_field_saves_nothing(
    client, staff_file, seeded_staff
):
    before = staff_file.read_text()

    client.patch('/amman-catering-staff/AC-0001', json={'name': 'Half', 'bogus': 1})

    assert staff_file.read_text() == before


@pytest.mark.parametrize('bad_number', ['0770 090', 'abc', '', 12345])
def test_update_staff_member_rejects_contact_number_that_is_not_only_digits(
    client, staff_file, seeded_staff, bad_number
):
    before = staff_file.read_text()

    response = client.patch(
        '/amman-catering-staff/AC-0001', json={'staff_contact_number': bad_number}
    )

    assert 'Unable to update Staff member AC-0001' in response.json()['message']
    assert staff_file.read_text() == before


def test_update_staff_member_rejects_non_object_body(client, seeded_staff):
    response = client.patch('/amman-catering-staff/AC-0001', json=['name'])

    assert response.status_code == 422


### DELETE /amman-catering-staff/{staff_id} ###


def test_delete_staff_member_removes_only_that_staff_member(
    client, staff_file, seeded_staff
):
    response = client.delete('/amman-catering-staff/AC-0001')

    assert response.json() == {'message': 'Staff member AC-0001 has now been deleted.'}
    assert saved_staff(staff_file) == [seeded_staff[1]]


def test_delete_staff_member_not_found_leaves_file_unchanged(
    client, staff_file, seeded_staff
):
    before = staff_file.read_text()

    response = client.delete('/amman-catering-staff/AC-0099')

    assert response.json() == {'message': 'Staff member AC-0099 not found.'}
    assert staff_file.read_text() == before


def test_delete_staff_member_twice_second_time_is_not_found(
    client, staff_file, seeded_staff
):
    client.delete('/amman-catering-staff/AC-0001')

    response = client.delete('/amman-catering-staff/AC-0001')

    assert response.json() == {'message': 'Staff member AC-0001 not found.'}
