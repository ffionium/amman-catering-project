import json
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, ValidationError

from amman_catering_project.common import (
    ACCOUNT_PREFIX,
    CompanyAccountId,
    ContactNumber,
    CustomerId,
    Money,
    next_id,
)

accounts_path_absolute = Path(__file__).parent.parent / 'data' / 'company_accounts.json'

router = APIRouter()


# Pydantic model for the request body (everything except the server-generated id)
class CompanyAccountCreate(BaseModel):
    name: str
    address: str
    # Looks up to a Customer. Optional because a Customer needs an Account to exist
    # first, so the main contact can only be set once that Customer has been created
    main_contact: CustomerId | None = None
    credit: Money = Decimal('0.00')  # money owed
    company_account_contact_email: str = ''
    company_account_contact_number: ContactNumber


# A full Account record, as stored in company_accounts.json
# Jobs are not stored here: a Job's own 'company_account' field is the only link between them
class CompanyAccount(CompanyAccountCreate):
    id: CompanyAccountId


def load_accounts():
    # null checks
    if (
        not accounts_path_absolute.exists()
        or accounts_path_absolute.stat().st_size == 0
    ):
        return []
    return json.loads(accounts_path_absolute.read_text())


def save_accounts(company_accounts: list):
    accounts_path_absolute.write_text(json.dumps(company_accounts, indent=4))


def find_account(company_account_id: str):
    company_accounts = load_accounts()
    for account in company_accounts:
        if account['id'] == company_account_id:
            return account
    return None


def main_contact_exists(customer_id: str | None) -> bool:
    # imported here because customers.py imports this module (circular import)
    from amman_catering_project.customers import find_customer

    return customer_id is None or find_customer(customer_id) is not None


@router.get('/company-accounts/{company_account_id}')
async def read_account(company_account_id: CompanyAccountId):
    returned_account = find_account(company_account_id)
    if returned_account is not None:
        return {
            'message': f'Hello, Account {company_account_id}! Here are your details:',
            'account': returned_account,
        }
    return {'message': f'Account {company_account_id} not found.'}


@router.post('/company-accounts')
async def create_account(account: CompanyAccountCreate):
    try:
        company_accounts = load_accounts()
    except json.JSONDecodeError as e:
        return {'message': f'Error: unable to create account: {e}'}

    if not main_contact_exists(account.main_contact):
        return {'message': f"Account's Main Contact {account.main_contact} not found."}

    new_account = account.model_dump(
        mode='json'
    )  # convert Pydantic model to dictionary
    new_account['id'] = next_id(ACCOUNT_PREFIX, (a['id'] for a in company_accounts))

    company_accounts.append(new_account)
    save_accounts(company_accounts)

    return {'message': 'Account created successfully'}


@router.delete('/company-accounts/{company_account_id}')
async def delete_account(company_account_id: CompanyAccountId):
    company_accounts = load_accounts()

    for index, account in enumerate(company_accounts):
        if account['id'] == company_account_id:
            del company_accounts[index]
            save_accounts(company_accounts)
            return {'message': f'Account {company_account_id} has now been deleted.'}

    return {'message': f'Account {company_account_id} not found.'}


# PATCH only updates the fields sent in the request body
@router.patch('/company-accounts/{company_account_id}')
async def update_account(company_account_id: CompanyAccountId, account_fields: dict):
    company_accounts = load_accounts()

    # check account exists
    for index, account in enumerate(company_accounts):
        if account['id'] == company_account_id:
            account_index = index
            break
    else:
        return {'message': f'Account {company_account_id} not found.'}

    # verify field names ('id' is not in CompanyAccountCreate, so it can't be changed)
    for key in account_fields:
        if key not in CompanyAccountCreate.model_fields:
            return {
                'message': f'Unable to update Account {company_account_id}. Please use valid field data.'
            }

    # verify the updated account still matches the model (e.g. correct types)
    updated_account = {**company_accounts[account_index], **account_fields}
    try:
        validated_account = CompanyAccount.model_validate(updated_account)
    except ValidationError:
        return {
            'message': f'Unable to update Account {company_account_id}. Please use valid field data.'
        }

    # only check the lookup when it is being changed
    if 'main_contact' in account_fields and not main_contact_exists(
        validated_account.main_contact
    ):
        return {
            'message': f'Unable to update Account {company_account_id}. Main Contact {validated_account.main_contact} not found.'
        }

    company_accounts[account_index] = validated_account.model_dump(mode='json')
    save_accounts(company_accounts)
    return {'message': f'Account {company_account_id} has now been updated.'}
