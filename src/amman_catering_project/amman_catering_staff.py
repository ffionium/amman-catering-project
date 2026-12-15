import json
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, ValidationError

from amman_catering_project.common import (
    STAFF_PREFIX,
    AmmanCateringStaffId,
    ContactNumber,
    next_id,
)

staff_path_absolute = (
    Path(__file__).parent.parent / 'data' / 'amman_catering_staff.json'
)

router = APIRouter()


# Pydantic model for the request body (everything except the server-generated id)
class AmmanCateringStaffCreate(BaseModel):
    name: str
    role: str
    staff_contact_email: str = ''
    staff_contact_number: ContactNumber


# A full Amman Catering Staff record, as stored in amman_catering_staff.json
class AmmanCateringStaff(AmmanCateringStaffCreate):
    id: AmmanCateringStaffId


def load_staff():
    # null checks
    if not staff_path_absolute.exists() or staff_path_absolute.stat().st_size == 0:
        return []
    return json.loads(staff_path_absolute.read_text())


def save_staff(staff: list):
    staff_path_absolute.write_text(json.dumps(staff, indent=4))


def find_staff_member(staff_id: str):
    for staff_member in load_staff():
        if staff_member['id'] == staff_id:
            return staff_member
    return None


@router.get('/amman-catering-staff/{staff_id}')
async def read_staff_member(staff_id: AmmanCateringStaffId):
    returned_staff_member = find_staff_member(staff_id)
    if returned_staff_member is not None:
        return {
            'message': f'Hello, Staff member {staff_id}! Here are your details:',
            'staff_member': returned_staff_member,
        }
    return {'message': f'Staff member {staff_id} not found.'}


@router.post('/amman-catering-staff')
async def create_staff_member(staff_member: AmmanCateringStaffCreate):
    try:
        staff = load_staff()
    except json.JSONDecodeError as e:
        return {'message': f'Error: unable to create staff member: {e}'}

    new_staff_member = staff_member.model_dump()  # convert Pydantic model to dictionary
    new_staff_member['id'] = next_id(STAFF_PREFIX, (s['id'] for s in staff))

    staff.append(new_staff_member)
    save_staff(staff)

    return {'message': 'Staff member created successfully'}


# PATCH only updates the fields sent in the request body
@router.patch('/amman-catering-staff/{staff_id}')
async def update_staff_member(staff_id: AmmanCateringStaffId, staff_fields: dict):
    staff = load_staff()

    # check staff member exists
    for index, staff_member in enumerate(staff):
        if staff_member['id'] == staff_id:
            staff_index = index
            break
    else:
        return {'message': f'Staff member {staff_id} not found.'}

    # verify field names ('id' is not in AmmanCateringStaffCreate, so it can't be changed)
    for key in staff_fields:
        if key not in AmmanCateringStaffCreate.model_fields:
            return {
                'message': f'Unable to update Staff member {staff_id}. Please use valid field data.'
            }

    # verify the updated staff member still matches the model (e.g. correct types)
    updated_staff_member = {**staff[staff_index], **staff_fields}
    try:
        validated_staff_member = AmmanCateringStaff.model_validate(updated_staff_member)
    except ValidationError:
        return {
            'message': f'Unable to update Staff member {staff_id}. Please use valid field data.'
        }

    staff[staff_index] = validated_staff_member.model_dump()
    save_staff(staff)
    return {'message': f'Staff member {staff_id} has now been updated.'}


@router.delete('/amman-catering-staff/{staff_id}')
async def delete_staff_member(staff_id: AmmanCateringStaffId):
    staff = load_staff()

    for index, staff_member in enumerate(staff):
        if staff_member['id'] == staff_id:
            del staff[index]
            save_staff(staff)
            return {'message': f'Staff member {staff_id} has now been deleted.'}

    return {'message': f'Staff member {staff_id} not found.'}
