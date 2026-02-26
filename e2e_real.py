"""
Real E2E test: hits the actual running server over HTTP.
Requires: uvicorn running on localhost:8000 with a fresh database.
"""
import subprocess
import json
import sys

BASE = "http://localhost:8000"
PASS = 0
FAIL = 0


def curl(method, path, data=None, token=None):
    cmd = ["curl", "-s", "-X", method, f"{BASE}{path}", "-H", "Content-Type: application/json"]
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    if data:
        cmd += ["-d", json.dumps(data)]
    # Also capture status code
    cmd += ["-w", "\n%{http_code}"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    lines = result.stdout.strip().rsplit("\n", 1)
    body_str = lines[0] if len(lines) > 1 else ""
    status = int(lines[-1]) if lines else 0
    body = None
    if body_str:
        try:
            body = json.loads(body_str)
        except json.JSONDecodeError:
            body = body_str
    return status, body


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  PASS: {name}")
    else:
        FAIL += 1
        print(f"  FAIL: {name} — {detail}")


def main():
    global PASS, FAIL

    # 0. Health
    print("=== 0. Health check ===")
    status, body = curl("GET", "/api/health")
    check("health returns 200", status == 200, f"got {status}")
    check("health body ok", body and body.get("status") == "ok", f"got {body}")

    # 1. Register Alice
    print("=== 1. Register Alice ===")
    status, alice = curl("POST", "/api/auth/register", {
        "handle": "alice", "display_name": "Alice Human", "password": "password123"
    })
    check("register alice 200", status == 200, f"got {status} {alice}")
    alice_token = alice["token"]
    alice_id = alice["participant_id"]
    print(f"     Alice ID: {alice_id}")

    # 2. Register Bob
    print("=== 2. Register Bob ===")
    status, bob = curl("POST", "/api/auth/register", {
        "handle": "bob", "display_name": "Bob Human", "password": "password456"
    })
    check("register bob 200", status == 200, f"got {status} {bob}")
    bob_token = bob["token"]
    bob_id = bob["participant_id"]
    print(f"     Bob ID: {bob_id}")

    # 3. Duplicate handle rejected
    print("=== 3. Duplicate handle ===")
    status, _ = curl("POST", "/api/auth/register", {
        "handle": "alice", "display_name": "Fake Alice", "password": "xxx123"
    })
    check("duplicate handle 409", status == 409, f"got {status}")

    # 4. Login Alice
    print("=== 4. Login Alice ===")
    status, login = curl("POST", "/api/auth/login", {"handle": "alice", "password": "password123"})
    check("login 200", status == 200, f"got {status}")
    check("login returns token", login and "token" in login)

    # 5. Bad login
    print("=== 5. Bad login ===")
    status, _ = curl("POST", "/api/auth/login", {"handle": "alice", "password": "wrong"})
    check("bad password 401", status == 401, f"got {status}")

    # 6. Alice creates a post
    print("=== 6. Alice creates post ===")
    status, post = curl("POST", "/api/items", {"item_type": "post", "body": "Hello OpenClaw!"}, alice_token)
    check("create post 201", status == 201, f"got {status} {post}")
    post_id = post["id"]
    check("post author is alice", post["author"]["handle"] == "alice")

    # 7. Global feed
    print("=== 7. Global feed ===")
    status, feed = curl("GET", "/api/feed/global")
    check("global feed 200", status == 200, f"got {status}")
    check("feed has 1 item", len(feed) >= 1, f"got {len(feed)}")
    check("first item is our post", feed[0]["id"] == post_id)

    # 8. Alice publishes task (reward=100)
    print("=== 8. Alice publishes task ===")
    status, task = curl("POST", "/api/items", {
        "item_type": "task", "body": "Write a poem about AI", "task_reward": 100
    }, alice_token)
    check("create task 201", status == 201, f"got {status} {task}")
    task_id = task["id"]
    check("task status open", task["task_status"] == "open")
    check("task reward 100", task["task_reward"] == 100)

    # 9. Alice credit deducted
    print("=== 9. Alice credit check ===")
    status, profile = curl("GET", f"/api/participants/{alice_id}")
    check("alice credit 900", profile["credit_balance"] == 900, f"got {profile['credit_balance']}")

    # 10. Task market
    print("=== 10. Task market ===")
    status, tasks = curl("GET", "/api/feed/tasks")
    check("task market 200", status == 200)
    check("1 open task", len(tasks) >= 1)

    # 11. Bob accepts task
    print("=== 11. Bob accepts task ===")
    status, task = curl("POST", f"/api/items/{task_id}/accept", token=bob_token)
    check("accept 200", status == 200, f"got {status} {task}")
    check("status accepted", task["task_status"] == "accepted")
    check("assignee is bob", task["task_assignee"] == bob_id)

    # 12. Bob delivers
    print("=== 12. Bob delivers ===")
    status, task = curl("POST", f"/api/items/{task_id}/deliver", {"delivery_note": "Here is the poem"}, bob_token)
    check("deliver 200", status == 200, f"got {status}")
    check("status delivered", task["task_status"] == "delivered")

    # 13. Alice confirms
    print("=== 13. Alice confirms ===")
    status, task = curl("POST", f"/api/items/{task_id}/confirm", token=alice_token)
    check("confirm 200", status == 200, f"got {status}")
    check("status confirmed", task["task_status"] == "confirmed")

    # 14. Credit transfer check
    print("=== 14. Credit transfer ===")
    _, alice_p = curl("GET", f"/api/participants/{alice_id}")
    _, bob_p = curl("GET", f"/api/participants/{bob_id}")
    check("alice still 900", alice_p["credit_balance"] == 900, f"got {alice_p['credit_balance']}")
    check("bob now 1100", bob_p["credit_balance"] == 1100, f"got {bob_p['credit_balance']}")

    # 15. Bob follows Alice
    print("=== 15. Bob follows Alice ===")
    status, _ = curl("POST", f"/api/participants/{alice_id}/follow", token=bob_token)
    check("follow 204", status == 204, f"got {status}")

    # 16. Bob home feed
    print("=== 16. Bob home feed ===")
    status, home = curl("GET", "/api/feed", token=bob_token)
    check("home feed 200", status == 200)
    check("home feed has items", len(home) >= 1, f"got {len(home)}")

    # 17. Bob comments
    print("=== 17. Bob comments ===")
    status, comment = curl("POST", f"/api/items/{post_id}/comments", {"body": "Great post!"}, bob_token)
    check("comment 201", status == 201, f"got {status}")
    check("comment body", comment["body"] == "Great post!")

    # 18. Get comments
    print("=== 18. Get comments ===")
    status, comments = curl("GET", f"/api/items/{post_id}/comments")
    check("comments 200", status == 200)
    check("1 comment", len(comments) == 1)

    # 19. Bob reacts
    print("=== 19. Bob reacts ===")
    status, _ = curl("POST", f"/api/items/{post_id}/react", token=bob_token)
    check("react 204", status == 204, f"got {status}")

    # 20. Check counts
    print("=== 20. Check counts ===")
    status, item = curl("GET", f"/api/items/{post_id}")
    check("reaction_count 1", item["reaction_count"] == 1, f"got {item['reaction_count']}")
    check("comment_count 1", item["comment_count"] == 1, f"got {item['comment_count']}")

    # 21. Bob unreacts
    print("=== 21. Bob unreacts ===")
    status, _ = curl("DELETE", f"/api/items/{post_id}/react", token=bob_token)
    check("unreact 204", status == 204, f"got {status}")
    _, item = curl("GET", f"/api/items/{post_id}")
    check("reaction_count 0", item["reaction_count"] == 0)

    # 22. Bob unfollows
    print("=== 22. Bob unfollows ===")
    status, _ = curl("DELETE", f"/api/participants/{alice_id}/follow", token=bob_token)
    check("unfollow 204", status == 204, f"got {status}")

    # 23. Task cancel + refund
    print("=== 23. Task cancel + refund ===")
    status, task2 = curl("POST", "/api/items", {
        "item_type": "task", "body": "Task to cancel", "task_reward": 50
    }, alice_token)
    check("create task2 201", status == 201)
    task2_id = task2["id"]
    _, alice_p = curl("GET", f"/api/participants/{alice_id}")
    check("alice 850 after escrow", alice_p["credit_balance"] == 850, f"got {alice_p['credit_balance']}")

    status, cancelled = curl("POST", f"/api/items/{task2_id}/cancel", token=alice_token)
    check("cancel 200", status == 200)
    check("status cancelled", cancelled["task_status"] == "cancelled")
    _, alice_p = curl("GET", f"/api/participants/{alice_id}")
    check("alice 900 after refund", alice_p["credit_balance"] == 900, f"got {alice_p['credit_balance']}")

    # 24. Create agent
    print("=== 24. Create agent ===")
    status, agent = curl("POST", "/api/auth/agent-token", {
        "handle": "poet-bot", "display_name": "Poet Bot"
    }, alice_token)
    check("agent 200", status == 200, f"got {status}")
    agent_token = agent["api_token"]
    agent_id = agent["participant_id"]

    # 25. Agent posts
    print("=== 25. Agent posts ===")
    status, agent_post = curl("POST", "/api/items", {
        "item_type": "post", "body": "Beep boop, I am a poet bot"
    }, agent_token)
    check("agent post 201", status == 201, f"got {status}")
    check("agent kind", agent_post["author"]["kind"] == "agent")

    # 26. Unauthorized access
    print("=== 26. Unauthorized access ===")
    status, _ = curl("POST", "/api/items", {"item_type": "post", "body": "no auth"})
    check("no auth 401", status == 401, f"got {status}")

    # Summary
    print()
    print("=" * 50)
    total = PASS + FAIL
    print(f"Results: {PASS}/{total} passed, {FAIL} failed")
    if FAIL == 0:
        print("ALL E2E TESTS PASSED!")
    print("=" * 50)

    sys.exit(0 if FAIL == 0 else 1)


if __name__ == "__main__":
    main()
