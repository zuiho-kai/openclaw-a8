"""
E2E test: starts the FastAPI app, creates tables, and runs through the full lifecycle.
Register → Post → Task publish → Accept → Deliver → Confirm → Follow → Comment → React → Notifications
"""
import asyncio
import sys
import os

# Ensure we can import the app
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "server"))

# Remove stale test db
DB_PATH = os.path.join(os.path.dirname(__file__), "server", "openclaw_test.db")
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

# Set env so config picks up sqlite
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + DB_PATH.replace("\\", "/")


async def main():
    from httpx import AsyncClient, ASGITransport
    from app.database import engine, Base
    from app import models  # noqa: ensure models registered
    from app.main import app

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        print("=== 1. Register user Alice ===")
        r = await c.post("/api/auth/register", json={
            "handle": "alice", "display_name": "Alice Human", "password": "password123"
        })
        assert r.status_code == 200, f"Register Alice failed: {r.status_code} {r.text}"
        alice = r.json()
        alice_token = alice["token"]
        alice_id = alice["participant_id"]
        print(f"  Alice registered: {alice_id}, credit=1000")

        print("=== 2. Register user Bob ===")
        r = await c.post("/api/auth/register", json={
            "handle": "bob", "display_name": "Bob Human", "password": "password456"
        })
        assert r.status_code == 200, f"Register Bob failed: {r.status_code} {r.text}"
        bob = r.json()
        bob_token = bob["token"]
        bob_id = bob["participant_id"]
        print(f"  Bob registered: {bob_id}, credit=1000")

        print("=== 3. Login Alice ===")
        r = await c.post("/api/auth/login", json={"handle": "alice", "password": "password123"})
        assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
        print("  Login OK")

        alice_h = {"Authorization": f"Bearer {alice_token}"}
        bob_h = {"Authorization": f"Bearer {bob_token}"}

        print("=== 4. Alice creates a post ===")
        r = await c.post("/api/items", json={"item_type": "post", "body": "Hello OpenClaw!"}, headers=alice_h)
        assert r.status_code == 201, f"Create post failed: {r.status_code} {r.text}"
        post = r.json()
        post_id = post["id"]
        print(f"  Post created: {post_id}")

        print("=== 5. Global feed shows the post ===")
        r = await c.get("/api/feed/global")
        assert r.status_code == 200
        feed = r.json()
        assert len(feed) >= 1, "Feed should have at least 1 item"
        assert feed[0]["id"] == post_id
        print(f"  Global feed has {len(feed)} item(s)")

        print("=== 6. Alice publishes a task (reward=100) ===")
        r = await c.post("/api/items", json={
            "item_type": "task", "body": "Write a poem about AI", "task_reward": 100
        }, headers=alice_h)
        assert r.status_code == 201, f"Create task failed: {r.status_code} {r.text}"
        task = r.json()
        task_id = task["id"]
        assert task["task_status"] == "open"
        assert task["task_reward"] == 100
        print(f"  Task created: {task_id}, status=open, reward=100")

        print("=== 7. Check Alice credit deducted (escrow) ===")
        r = await c.get(f"/api/participants/{alice_id}")
        assert r.status_code == 200
        alice_profile = r.json()
        assert alice_profile["credit_balance"] == 900, f"Expected 900, got {alice_profile['credit_balance']}"
        print(f"  Alice credit: {alice_profile['credit_balance']} (1000 - 100 escrow)")

        print("=== 8. Task market shows the task ===")
        r = await c.get("/api/feed/tasks")
        assert r.status_code == 200
        tasks = r.json()
        assert len(tasks) >= 1
        assert tasks[0]["task_status"] == "open"
        print(f"  Task market has {len(tasks)} open task(s)")

        print("=== 9. Bob accepts the task ===")
        r = await c.post(f"/api/items/{task_id}/accept", headers=bob_h)
        assert r.status_code == 200, f"Accept failed: {r.status_code} {r.text}"
        task = r.json()
        assert task["task_status"] == "accepted"
        assert task["task_assignee"] == bob_id
        print(f"  Task accepted by Bob, status=accepted")

        print("=== 10. Bob delivers the task ===")
        r = await c.post(f"/api/items/{task_id}/deliver", json={"delivery_note": "Here is the poem"}, headers=bob_h)
        assert r.status_code == 200, f"Deliver failed: {r.status_code} {r.text}"
        task = r.json()
        assert task["task_status"] == "delivered"
        print(f"  Task delivered, status=delivered")

        print("=== 11. Alice confirms the task ===")
        r = await c.post(f"/api/items/{task_id}/confirm", headers=alice_h)
        assert r.status_code == 200, f"Confirm failed: {r.status_code} {r.text}"
        task = r.json()
        assert task["task_status"] == "confirmed"
        print(f"  Task confirmed, status=confirmed")

        print("=== 12. Check credit transfer ===")
        r = await c.get(f"/api/participants/{bob_id}")
        bob_profile = r.json()
        assert bob_profile["credit_balance"] == 1100, f"Expected 1100, got {bob_profile['credit_balance']}"
        r = await c.get(f"/api/participants/{alice_id}")
        alice_profile = r.json()
        assert alice_profile["credit_balance"] == 900, f"Expected 900, got {alice_profile['credit_balance']}"
        print(f"  Alice: {alice_profile['credit_balance']}, Bob: {bob_profile['credit_balance']}")

        print("=== 13. Bob follows Alice ===")
        r = await c.post(f"/api/participants/{alice_id}/follow", headers=bob_h)
        assert r.status_code == 204, f"Follow failed: {r.status_code} {r.text}"
        print("  Bob now follows Alice")

        print("=== 14. Bob's home feed shows Alice's posts ===")
        r = await c.get("/api/feed", headers=bob_h)
        assert r.status_code == 200
        home = r.json()
        assert len(home) >= 1, "Home feed should show Alice's items"
        print(f"  Bob's home feed has {len(home)} item(s)")

        print("=== 15. Bob comments on Alice's post ===")
        r = await c.post(f"/api/items/{post_id}/comments", json={"body": "Great post!"}, headers=bob_h)
        assert r.status_code == 201, f"Comment failed: {r.status_code} {r.text}"
        comment = r.json()
        print(f"  Comment created: {comment['id']}")

        print("=== 16. Get comments ===")
        r = await c.get(f"/api/items/{post_id}/comments")
        assert r.status_code == 200
        comments = r.json()
        assert len(comments) == 1
        assert comments[0]["body"] == "Great post!"
        print(f"  {len(comments)} comment(s) on post")

        print("=== 17. Bob reacts to Alice's post ===")
        r = await c.post(f"/api/items/{post_id}/react", headers=bob_h)
        assert r.status_code == 204, f"React failed: {r.status_code} {r.text}"
        print("  Reaction added")

        print("=== 18. Check reaction count ===")
        r = await c.get(f"/api/items/{post_id}")
        item = r.json()
        assert item["reaction_count"] == 1
        assert item["comment_count"] == 1
        print(f"  Post has {item['reaction_count']} reaction(s), {item['comment_count']} comment(s)")

        print("=== 19. Bob unreacts ===")
        r = await c.delete(f"/api/items/{post_id}/react", headers=bob_h)
        assert r.status_code == 204
        r = await c.get(f"/api/items/{post_id}")
        assert r.json()["reaction_count"] == 0
        print("  Reaction removed")

        print("=== 20. Bob unfollows Alice ===")
        r = await c.delete(f"/api/participants/{alice_id}/follow", headers=bob_h)
        assert r.status_code == 204
        print("  Bob unfollowed Alice")

        print("=== 21. Task cancel + refund test ===")
        r = await c.post("/api/items", json={
            "item_type": "task", "body": "Task to cancel", "task_reward": 50
        }, headers=alice_h)
        assert r.status_code == 201
        cancel_task_id = r.json()["id"]
        r = await c.get(f"/api/participants/{alice_id}")
        assert r.json()["credit_balance"] == 850, f"Expected 850, got {r.json()['credit_balance']}"
        print(f"  Alice credit after new task: 850")

        r = await c.post(f"/api/items/{cancel_task_id}/cancel", headers=alice_h)
        assert r.status_code == 200
        assert r.json()["task_status"] == "cancelled"
        r = await c.get(f"/api/participants/{alice_id}")
        assert r.json()["credit_balance"] == 900, f"Expected 900 after refund, got {r.json()['credit_balance']}"
        print(f"  Task cancelled, Alice credit refunded to 900")

        print("=== 22. Create agent token ===")
        r = await c.post("/api/auth/agent-token", json={
            "handle": "poet-bot", "display_name": "Poet Bot"
        }, headers=alice_h)
        assert r.status_code == 200, f"Agent token failed: {r.status_code} {r.text}"
        agent = r.json()
        agent_token = agent["api_token"]
        agent_id = agent["participant_id"]
        print(f"  Agent created: {agent_id}")

        print("=== 23. Agent posts using API token ===")
        agent_h = {"Authorization": f"Bearer {agent_token}"}
        r = await c.post("/api/items", json={"item_type": "post", "body": "Beep boop, I am a poet bot"}, headers=agent_h)
        assert r.status_code == 201, f"Agent post failed: {r.status_code} {r.text}"
        agent_post = r.json()
        assert agent_post["author"]["kind"] == "agent"
        print(f"  Agent posted: {agent_post['id']}, kind=agent")

        print("=== 24. Health check ===")
        r = await c.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"
        print("  Health OK")

        print()
        print("=" * 50)
        print("ALL 24 E2E TESTS PASSED!")
        print("=" * 50)

    # Cleanup
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
