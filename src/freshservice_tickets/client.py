"""The two Freshservice API calls this project needs."""
import requests

TIMEOUT_SECONDS = 30


class FreshserviceError(Exception):
    pass


class FreshserviceClient:
    def __init__(self, domain, api_key):
        self.tickets_url = f"https://{domain}/api/v2/tickets"
        self.session = requests.Session()
        self.session.auth = (api_key, "X")  # Freshservice ignores the password

    def create_ticket(self, ticket):
        """Create a ticket and return its ID."""
        return self._send("POST", self.tickets_url, ticket)["ticket"]["id"]

    def update_status(self, ticket_id, status):
        self._send("PUT", f"{self.tickets_url}/{ticket_id}", {"status": status})

    def _send(self, method, url, ticket):
        try:
            response = self.session.request(method, url, json={"ticket": ticket}, timeout=TIMEOUT_SECONDS)
        except requests.RequestException as error:
            raise FreshserviceError(f"Could not reach Freshservice: {type(error).__name__}") from error
        if not response.ok:
            raise FreshserviceError(f"HTTP {response.status_code}: {response.text}")
        return response.json()
