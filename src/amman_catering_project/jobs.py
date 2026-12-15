import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Self

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, Field, ValidationError, model_validator

from amman_catering_project.common import (
    JOB_PREFIX,
    CompanyAccountId,
    CustomerId,
    JobId,
    Money,
    next_id,
)
from amman_catering_project.company_accounts import find_account
from amman_catering_project.customers import find_customer

jobs_path_absolute = Path(__file__).parent.parent / 'data' / 'jobs.json'

router = APIRouter()


# Pydantic model for the request body (everything except the server-generated id)
class JobCreate(BaseModel):
    name: str
    company_account: CompanyAccountId  # looks up to a Company Account
    customer: CustomerId  # looks up to a Customer
    details: str = ''
    cost: Money = Field(ge=0)
    # dates must include a timezone, e.g. '2026-12-14T09:30:00Z'
    request_date: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    completion_date: AwareDatetime | None = None  # empty until the job is complete

    @model_validator(mode='after')
    def completion_is_not_before_request(self) -> Self:
        if (
            self.completion_date is not None
            and self.completion_date < self.request_date
        ):
            raise ValueError('completion_date cannot be before request_date')
        return self


# A full Job record, as stored in jobs.json
class Job(JobCreate):
    id: JobId


def load_jobs():
    # null checks
    if not jobs_path_absolute.exists() or jobs_path_absolute.stat().st_size == 0:
        return []
    return json.loads(jobs_path_absolute.read_text())


def save_jobs(jobs: list):
    jobs_path_absolute.write_text(json.dumps(jobs, indent=4))


def find_job(job_id: str):
    for job in load_jobs():
        if job['id'] == job_id:
            return job
    return None


def find_lookup_problem(job: JobCreate) -> str | None:
    """Return a message for the first broken lookup on a job, or None if all are valid.

    The Company Account and Customer must both exist, and the Customer must belong to the Job's Company Account.
    """
    if find_account(job.company_account) is None:
        return f'Company Account {job.company_account} not found.'

    customer = find_customer(job.customer)
    if customer is None:
        return f'Customer {job.customer} not found.'
    if customer['company_account'] != job.company_account:
        return f'Customer {job.customer} does not belong to Company Account {job.company_account}.'
    return None


@router.get('/jobs/{job_id}')
async def read_job(job_id: JobId):
    returned_job = find_job(job_id)
    if returned_job is not None:
        return {
            'message': f'Hello, Job {job_id}! Here are your details:',
            'job': returned_job,
        }
    return {'message': f'Job {job_id} not found.'}


@router.post('/jobs')
async def create_job(job: JobCreate):
    try:
        jobs = load_jobs()
    except json.JSONDecodeError as e:
        return {'message': f'Error: unable to create job: {e}'}

    problem = find_lookup_problem(job)
    if problem is not None:
        return {'message': f'Unable to create Job. {problem}'}

    new_job = job.model_dump(mode='json')  # convert Pydantic model to dictionary
    new_job['id'] = next_id(JOB_PREFIX, (j['id'] for j in jobs))

    jobs.append(new_job)
    save_jobs(jobs)

    return {'message': 'Job created successfully'}


# PATCH only updates the fields sent in the request body
@router.patch('/jobs/{job_id}')
async def update_job(job_id: JobId, job_fields: dict):
    jobs = load_jobs()

    # check job exists
    for index, job in enumerate(jobs):
        if job['id'] == job_id:
            job_index = index
            break
    else:
        return {'message': f'Job {job_id} not found.'}

    # verify field names ('id' is not in JobCreate, so it can't be changed)
    for key in job_fields:
        if key not in JobCreate.model_fields:
            return {
                'message': f'Unable to update Job {job_id}. Please use valid field data.'
            }

    # verify the updated job still matches the model (e.g. correct types)
    updated_job = {**jobs[job_index], **job_fields}
    try:
        validated_job = Job.model_validate(updated_job)
    except ValidationError:
        return {
            'message': f'Unable to update Job {job_id}. Please use valid field data.'
        }

    # only check the lookups when one of them is being changed
    if 'company_account' in job_fields or 'customer' in job_fields:
        problem = find_lookup_problem(validated_job)
        if problem is not None:
            return {'message': f'Unable to update Job {job_id}. {problem}'}

    jobs[job_index] = validated_job.model_dump(mode='json')
    save_jobs(jobs)
    return {'message': f'Job {job_id} has now been updated.'}


@router.delete('/jobs/{job_id}')
async def delete_job(job_id: JobId):
    jobs = load_jobs()

    for index, job in enumerate(jobs):
        if job['id'] == job_id:
            del jobs[index]
            save_jobs(jobs)
            return {'message': f'Job {job_id} has now been deleted.'}

    return {'message': f'Job {job_id} not found.'}
