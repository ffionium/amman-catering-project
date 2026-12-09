import json
from httpx import Client

test_account1 = {
	'name': 'Amman Catering',
	'address': 'Unit 4/ 7 Glanamman Workshops Tabernacle Road Glanamman Ammanford SA18 2YB',
	'main_contact': 'David Rees',
	'credit': 1000.0,
	'jobs': ['0001', '0001', '0003'],
	'contact_email': 'david@acewales.com',
	'contact_phone': '01269 822833'
}

# send POST request to create account

client = Client(base_url='http://localhost:8000')
response = client.post('/accounts', json=test_account1)
print(response.json())