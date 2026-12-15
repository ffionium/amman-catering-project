from fastapi import FastAPI

from amman_catering_project.amman_catering_staff import router as staff_router
from amman_catering_project.company_accounts import router as accounts_router
from amman_catering_project.customers import router as customers_router
from amman_catering_project.jobs import router as jobs_router

# instance of FastAPI class
app = FastAPI()
app.include_router(accounts_router)
app.include_router(customers_router)
app.include_router(jobs_router)
app.include_router(staff_router)


# Python decorator: The @app.get('/') tells FastAPI that the function right below is in charge of handling requests that go to:
# the path /
# using a HTTP get operation
@app.get('/amman-catering-equipment')
async def welcome_message():
    return {'message': 'Croeso i Amman Catering!'}
