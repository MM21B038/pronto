
import asyncio
from src.pronto.db.create import create_db_table

async def main():
    response = await create_db_table(
        pronto_id="pronto_7932_ft0WM4",
        table_name="test"
    )
    return response

if __name__=="__main__":
    asyncio.run(main())