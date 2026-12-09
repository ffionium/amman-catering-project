import json
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

accounts_path_absolute = Path(__file__).parent.parent / 'data' / 'accounts.json'

# instance of FastAPI class
app = FastAPI()


# Python decorator: The @app.get('/') tells FastAPI that the function right below is in charge of handling requests that go to:
# the path /
# using a HTTP get operation
@app.get('/amman-catering-equipment')
async def welcome_message():
    return {'message': 'Croeso i Amman Catering!'}


### ACCOUNTS ###


# account_create needs to have valid JSON object in request body
# Pydantic model for the request body
class Account(BaseModel):
    name: str
    address: str
    main_contact: str
    credit: float = 0.0
    jobs: list[str] = []
    contact_email: str = ''
    contact_phone: str


def load_accounts():
    # null checks
    if (
        not accounts_path_absolute.exists()
        or accounts_path_absolute.stat().st_size == 0
    ):
        return []
    return json.loads(accounts_path_absolute.read_text())


def find_account(account_id: int):
    accounts = load_accounts()
    for account in accounts:
        if account['id'] == account_id:
            return account
    return None


@app.get('/accounts/{account_id}')
async def read_account(account_id: int):
    returned_account = find_account(account_id)
    if returned_account is not None:
        return {
            'message': f'Hello, Account {account_id}! Here are your details:',
            'account': returned_account,
        }
    return {'message': f'Account {account_id} not found.'}


@app.post('/accounts')
async def create_account(account: Account):
    try:
        accounts = load_accounts()
    except json.JSONDecodeError as e:
        return {'message': f'Error: unable to create account: {e}'}

    new_account = account.model_dump()  # convert Pydantic model to dictionary
    new_account['id'] = max((a['id'] for a in accounts), default=0) + 1

    accounts.append(new_account)
    accounts_path_absolute.write_text(json.dumps(accounts, indent=4))

    return {'message': 'Account created successfully'}


@app.delete('/accounts/{account_id}')
async def delete_account(account_id: int):

    returned_account = find_account(account_id)
    if returned_account is not None:
        # delete operation here
        accounts = load_accounts()
        account_found = False
        for index, account in enumerate(accounts):
            if account['id'] == account_id:
                del accounts[index]
                account_found = True
                break

        if account_found:
            accounts_path_absolute.write_text(json.dumps(accounts, indent=4))
            return {'message': f'Account {account_id} has now been deleted.'}
    return {'message': f'Account {account_id} not found.'}


@app.patch('/accounts/{account_id}')
async def update_account(account_id: int, account_fields: dict):

    accounts = load_accounts()

    # check account exists
    account_index = None
    for index, account in enumerate(accounts):
        if account['id'] == account_id:
            account_index = index
            break
    else:
        return {'message': f'Account {account_id} not found.'}

    # verify and update fields
    for key in account_fields:
        if key not in Account.model_fields:
            return {
                'message': f'Unable to update Account {account_id}. Please use valid field data.'
            }
        else:
            accounts[account_index][key] = account_fields[key]

    accounts_path_absolute.write_text(json.dumps(accounts, indent=4))
    return {'message': f'Account {account_id} has now been updated.'}
