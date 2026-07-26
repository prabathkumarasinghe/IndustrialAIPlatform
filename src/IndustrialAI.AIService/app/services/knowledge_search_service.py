from typing import List, Dict


class KnowledgeSearchService:
    """
    Simulates searching maintenance manuals and knowledge documents.
    Replace this with Azure AI Search in Phase 9.
    """

    def __init__(self):
        self.documents = [
            {
                "title": "Cooling System Manual",
                "content": "If machine temperature exceeds 90°C, inspect the cooling fan and coolant level."
            },
            {
                "title": "Bearing Maintenance Guide",
                "content": "High vibration usually indicates worn bearings. Inspect bearings and lubricate if required."
            },
            {
                "title": "Pressure System Manual",
                "content": "Pressure above 120 PSI may indicate a blocked valve or filter."
            }
        ]

    def search(self, query: str) -> List[Dict]:
        query = query.lower()

        results = []

        for doc in self.documents:
            if (
                query in doc["title"].lower()
                or query in doc["content"].lower()
            ):
                results.append(doc)

        return results