#!/usr/bin/env python3
"""
Pull real contribution numbers for the hamster card and write pet/stats.json.

  USER   github login            (default: repo owner)
  TOKEN  token with read:user    (GITHUB_TOKEN works for public data)
"""

import datetime as dt
import json, os, pathlib, sys, urllib.request

API = "https://api.github.com/graphql"

QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    createdAt
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def gql(token, variables):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "tiny-hamster"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(f"github api: {body['errors']}")
    return body["data"]["user"]


def main():
    login = os.environ.get("USER_LOGIN") or os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not (login and token):
        sys.exit("set USER_LOGIN and TOKEN")

    now = dt.datetime.now(dt.timezone.utc)
    user = gql(token, {
        "login": login,
        "from": (now - dt.timedelta(days=366)).isoformat(),
        "to": now.isoformat(),
    })

    days = {}
    for wk in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in wk["contributionDays"]:
            days[d["date"]] = d["contributionCount"]

    today = now.date()
    fed = sum(days.get((today - dt.timedelta(days=i)).isoformat(), 0)
              for i in range(7))

    # streak: today may still be empty, so let it start at yesterday
    streak, cursor = 0, today
    if not days.get(today.isoformat(), 0):
        cursor = today - dt.timedelta(days=1)
    while days.get(cursor.isoformat(), 0) > 0:
        streak += 1
        cursor -= dt.timedelta(days=1)

    created = dt.datetime.fromisoformat(
        user["createdAt"].replace("Z", "+00:00")).date()

    out = {"fed": fed, "streak": streak, "age": (today - created).days,
           "updated": now.isoformat(timespec="seconds")}
    path = pathlib.Path(__file__).resolve().parent.parent / "pet" / "stats.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
