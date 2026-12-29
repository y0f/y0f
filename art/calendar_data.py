"""The last year of contributions, from the GitHub API."""
import json
import time
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""


def ask(query, variables, token, waits=(5, 20)):
    """Asks again after a short wait if GitHub fails, because most failures pass within a minute."""
    for wait in waits:
        try:
            return ask_once(query, variables, token)
        except (OSError, ValueError, RuntimeError):
            time.sleep(wait)
    return ask_once(query, variables, token)


def ask_once(query, variables, token):
    body = json.dumps({"query": query, "variables": variables}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if "errors" in reply:
        raise RuntimeError(reply["errors"])
    return reply["data"]


def fetch_weeks(login, token):
    weeks = ask(QUERY, {"login": login}, token)["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    if not weeks:
        raise RuntimeError("GitHub returned an empty calendar")
    return weeks
