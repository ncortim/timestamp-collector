from fastapi import FastAPI, APIRouter, Query

app = FastAPI()

# fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]
fake_items_db = []

router = APIRouter(
    prefix="/timestamps",
    tags=["Timestamps"]
)

@router.get(
    "/",
    summary="Get latest timestamps",
    description="Fetches the most recent timestamps stored in the SQLite",
)
# async def read_timestamp(skip: int = 0, limit: int = 10):
async def timestamps(
    number: int = Query(
        10, description="Number of timestamps to return (default is 10)"
    )
):
    """
    Return the latest N timestamps from the database.

    - **number**: number of timestamps to return (must be positive)
    """
    # return {"timestamp_id": timestamp_id}
    # return fake_items_db[skip:skip+limit]
    return fake_items_db[0:number]

app.include_router(router)