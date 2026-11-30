import argparse
import asyncio

import httpx


async def run_demo(
    base_url: str,
    token: str,
    event_id: str,
    requests: int,
    quantity: int,
) -> None:
    headers = {"Authorization": f"Bearer {token}"}
    timeout = httpx.Timeout(30.0)
    limits = httpx.Limits(max_connections=requests)
    async with httpx.AsyncClient(
        base_url=base_url,
        headers=headers,
        timeout=timeout,
        limits=limits,
    ) as client:
        responses = await asyncio.gather(
            *(
                client.post(
                    "/bookings",
                    json={"event_id": event_id, "quantity": quantity},
                )
                for _ in range(requests)
            )
        )

    confirmed = sum(response.status_code == 201 for response in responses)
    rejected = sum(response.status_code == 409 for response in responses)
    unexpected = [
        response.status_code
        for response in responses
        if response.status_code not in {201, 409}
    ]
    print(f"Requests: {requests}")
    print(f"Confirmed: {confirmed}")
    print(f"Rejected (sold out): {rejected}")
    if unexpected:
        print(f"Unexpected status codes: {unexpected}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send concurrent ticket booking requests.")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--token", required=True, help="Bearer token for an existing user.")
    parser.add_argument("--event-id", required=True)
    parser.add_argument("--requests", type=int, default=50)
    parser.add_argument("--quantity", type=int, default=1)
    args = parser.parse_args()
    if args.requests <= 0 or args.quantity <= 0:
        parser.error("--requests and --quantity must be positive integers.")
    asyncio.run(
        run_demo(
            args.base_url,
            args.token,
            args.event_id,
            args.requests,
            args.quantity,
        )
    )


if __name__ == "__main__":
    main()