
import asyncio
from fastmcp import Client

async def main():
    async with Client("http://localhost:8080/mcp") as client:
        await client.call_tool(
            "process_all_invoices",
            {
                "folder_path": "/home/alfredo_ismael27/mercadona-processing-invoices/mercadona",
                "output_csv": "/home/alfredo_ismael27/mercadona-processing-invoices/output/invoices.csv",
            },
        )

if __name__ == "__main__":
    asyncio.run(main())
