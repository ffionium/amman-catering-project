from fastapi import FastAPI

# instance of FastAPI class
app = FastAPI()

# Python decorator: The @app.get("/") tells FastAPI that the function right below is in charge of handling requests that go to:
# the path /
# using a HTTP get operation

# gets root ("/")
# which runs the function
@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get('/amman-catering-equipment')
async def welcome_message():
	return {'message': 'Croeso i Amman Catering!'}

@app.get("/accounts/{account_id}")
async def read_account(account_id: int):
	if account_id == 1:
		return {"message": "Hello, Account 1!"}
	else:
		return {"item_id": account_id}