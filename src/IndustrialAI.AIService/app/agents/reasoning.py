import re


class ReasoningService:
    """
    Provides deterministic reasoning helpers used by SupervisorAgent.
    """

    @staticmethod
    def extract_machine_id(
        message: str,
    ) -> str | None:
        """
        Extract a machine identifier such as M-101 from a message.
        """

        match = re.search(
            r"\b[A-Za-z]+-\d+\b",
            message,
            flags=re.IGNORECASE,
        )

        if match is None:
            return None

        return match.group(0).upper()

    @staticmethod
    def build_objective(
        message: str,
        machine_id: str | None = None,
    ) -> str:
        """
        Build the investigation objective given to AgentPlanner.
        """

        clean_message = message.strip()

        if machine_id:
            return (
                f"Investigate Machine {machine_id} using available "
                f"industrial AI tools and answer the user's request: "
                f"{clean_message}"
            )

        return (
            "Investigate the industrial equipment request using the "
            f"available tools and provide a grounded answer: "
            f"{clean_message}"
        )