import asyncio

from app.dependencies.rag import get_rag_client


async def main() -> None:
    rag_client = get_rag_client()

    documents = await rag_client.search(
        query=(
            "What should be done when the bearing "
            "temperature exceeds 90 degrees?"
        ),
        machine_id="M-101",
        machine_type="industrial_motor",
        top_k=5,
        user_roles=[
            "MaintenanceEngineer",
        ],
        tenant_id="tenant-001",
    )

    print(f"Found {len(documents)} documents")

    for index, document in enumerate(
        documents,
        start=1,
    ):
        print(f"\nDocument {index}")
        print(
            "Name:",
            document.get("document_name"),
        )
        print(
            "Page:",
            document.get("page_number"),
        )
        print(
            "Content:",
            document.get("content"),
        )


if __name__ == "__main__":
    asyncio.run(main())