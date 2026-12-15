from httpx import Client

test_account1 = {
    'name': 'Test Account 1',
    'address': '123 Test Street, Test City, Test Country',
    'credit': '1000.00',
    'company_account_contact_email': 'david@test.com',
    'company_account_contact_number': '01234567890',
}

test_customer1 = {
    'name': 'Customer 1',
    'company_account': 'CA-0002',
    'customer_contact_email': 'customer1@example.com',
    'customer_contact_number': '1234567890',
}

# send POST request to create account

client = Client(base_url='http://localhost:8000')
response = client.post('/company-accounts', json=test_account1)
print(response.json())
