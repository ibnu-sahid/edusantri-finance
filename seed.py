"""
seed.py
=======
EduSantri Finance Service — Seed Demo Data.

Usage:
    docker compose exec finance_service python seed.py
"""
import asyncio
import httpx

AUTH_URL = "http://edusantri_auth:8001"
FINANCE_URL = "http://localhost:8003"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin123!"

FEES = [
    {"name": "SPP Bulanan", "amount": 150000, "period": "monthly", "description": "Biaya SPP regular per bulan"},
    {"name": "SPP Tahunan", "amount": 1500000, "period": "annual", "description": "Biaya SPP setahun (dibayar di awal)"},
    {"name": "Kos & Makan", "amount": 500000, "period": "monthly", "description": "Biaya kos dan makan per bulan"},
    {"name": "Seragam & Buku", "amount": 750000, "period": "one_time", "description": "Paket seragam dan buku tahun ajaran baru"},
    {"name": "Ekstrakurikuler", "amount": 100000, "period": "monthly", "description": "Biaya ekstrakurikuler per bulan"},
    {"name": "Sumbangan Pembangunan", "amount": 2000000, "period": "one_time", "description": "Sumbangan pembangunan gedung (tahun pertama)"},
]

# Auth users: admin(1), staff1(2), teacher1(3), student1(4), parent1(5)
# then student seed: ahmad(6)..olivia(21)
# fee_indices reference FEES list index (0-based): 0=SPP Bulanan, 1=SPP Tahunan, ...
INVOICES = [
    {"student_user_id": 6, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 7, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 8, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 9, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 10, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 11, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 12, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 13, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 14, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 15, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 16, "fee_indices": [0, 2, 4], "due_date": "2026-06-10"},
    {"student_user_id": 17, "fee_indices": [0, 2, 4], "due_date": "2026-06-10"},
    {"student_user_id": 18, "fee_indices": [0, 2, 4], "due_date": "2026-06-10"},
    {"student_user_id": 19, "fee_indices": [0, 2, 4], "due_date": "2026-06-10"},
    {"student_user_id": 20, "fee_indices": [0, 2], "due_date": "2026-06-10"},
    {"student_user_id": 21, "fee_indices": [0, 2], "due_date": "2026-06-10"},
]


async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{AUTH_URL}/api/v1/auth/login",
            data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        resp.raise_for_status()
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        print("Logged in as admin.\n")

        fee_ids_by_name = {}
        for i, f in enumerate(FEES):
            resp = await client.post(f"{FINANCE_URL}/api/v1/fees/", json=f, headers=headers)
            data = resp.json()
            fee_ids_by_name[data["name"]] = data["id"]
            print(f"  Fee: {data['name']} (Rp{data['amount']}, id={data['id']})")
        print()

        for inv in INVOICES:
            for fee_index in inv["fee_indices"]:
                fee = FEES[fee_index]
                fee_id = fee_ids_by_name[fee["name"]]
                payload = {
                    "student_user_id": inv["student_user_id"],
                    "fee_id": fee_id,
                    "amount_due": float(fee["amount"]),
                    "due_date": inv["due_date"],
                    "period_start": None if fee["period"] == "one_time" else "2026-06-01",
                    "period_end": None if fee["period"] == "one_time" else "2026-06-30",
                }
                resp = await client.post(f"{FINANCE_URL}/api/v1/invoices/", json=payload, headers=headers)
                if resp.status_code == 201:
                    data = resp.json()
                    print(f"  Invoice: {data['id']} (student={data['student_user_id']}, fee={fee['name']}, Rp{data['amount_due']})")
                else:
                    print(f"  ERROR: {resp.status_code} {resp.text}")
        print("\nSeed complete!")


if __name__ == "__main__":
    asyncio.run(main())
