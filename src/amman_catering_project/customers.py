import json
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, ValidationError

from amman_catering_project.common import (
    CUSTOMER_PREFIX,
    CompanyAccountId,
    ContactNumber,
    CustomerId,
    next_id,
)
from amman_catering_project.company_accounts import find_account

customers_path_absolute = Path(__file__).parent.parent / 'data' / 'customers.json'

router = APIRouter()


# Pydantic model for the request body (everything except the server-generated id)
class CustomerCreate(BaseModel):
    name: str
    company_account: CompanyAccountId  # looks up to a Company Account
    customer_contact_email: str = ''
    customer_contact_number: ContactNumber


# A full Customer record, as stored in customers.json
class Customer(CustomerCreate):
    id: CustomerId


def load_customers():
    # null checks
    if (
        not customers_path_absolute.exists()
        or customers_path_absolute.stat().st_size == 0
    ):
        return []
    return json.loads(customers_path_absolute.read_text())


def save_customers(customers: list):
    customers_path_absolute.write_text(json.dumps(customers, indent=4))


def find_customer(customer_id: str):
    for customer in load_customers():
        if customer['id'] == customer_id:
            return customer
    return None


@router.get('/customers/{customer_id}')
async def read_customer(customer_id: CustomerId):
    returned_customer = find_customer(customer_id)
    if returned_customer is not None:
        return {
            'message': f'Hello, Customer {customer_id}! Here are your details:',
            'customer': returned_customer,
        }
    return {'message': f'Customer {customer_id} not found.'}


@router.post('/customers')
async def create_customer(customer: CustomerCreate):
    try:
        customers = load_customers()
    except json.JSONDecodeError as e:
        return {'message': f'Error: unable to create customer: {e}'}

    account = find_account(customer.company_account)
    if account is None:
        return {
            'message': f"Customer's Company Account {customer.company_account} not found."
        }

    new_customer = customer.model_dump()  # convert Pydantic model to dictionary
    new_customer['id'] = next_id(CUSTOMER_PREFIX, (c['id'] for c in customers))

    customers.append(new_customer)
    save_customers(customers)

    return {'message': 'Customer created successfully'}


# PATCH only updates the fields sent in the request body
@router.patch('/customers/{customer_id}')
async def update_customer(customer_id: CustomerId, customer_fields: dict):
    customers = load_customers()

    # check customer exists
    for index, customer in enumerate(customers):
        if customer['id'] == customer_id:
            customer_index = index
            break
    else:
        return {'message': f'Customer {customer_id} not found.'}

    # verify field names ('id' is not in CustomerCreate, so it can't be changed)
    for key in customer_fields:
        if key not in CustomerCreate.model_fields:
            return {
                'message': f'Unable to update Customer {customer_id}. Please use valid field data.'
            }

    # verify the updated customer still matches the model (e.g. correct types)
    updated_customer = {**customers[customer_index], **customer_fields}
    try:
        validated_customer = Customer.model_validate(updated_customer)
    except ValidationError:
        return {
            'message': f'Unable to update Customer {customer_id}. Please use valid field data.'
        }

    if find_account(validated_customer.company_account) is None:
        return {
            'message': f'Unable to update Customer {customer_id}. Company Account {validated_customer.company_account} not found.'
        }

    customers[customer_index] = validated_customer.model_dump()
    save_customers(customers)
    return {'message': f'Customer {customer_id} has now been updated.'}


@router.delete('/customers/{customer_id}')
async def delete_customer(customer_id: CustomerId):
    customers = load_customers()

    for index, customer in enumerate(customers):
        if customer['id'] == customer_id:
            del customers[index]
            save_customers(customers)
            return {'message': f'Customer {customer_id} has now been deleted.'}

    return {'message': f'Customer {customer_id} not found.'}
