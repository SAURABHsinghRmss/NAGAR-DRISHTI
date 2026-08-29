import asyncio
import argparse
import os
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.user import User
from app.enums.user_role import UserRole
from app.enums.account_status import AccountStatus
from app.core.security import hash_password, create_access_token
from sqlalchemy.future import select
# Import all models to register them in Base.metadata
import app.models

async def main(username: str, email: str, password: str):
    # Automatically sync tables first (similar to backend main.py lifespan)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("PostgreSQL tables synchronized.")

    async with AsyncSessionLocal() as session:
        # Check if demo user exists by username or email
        email_result = await session.execute(select(User).filter(User.email == email))
        user = email_result.scalars().first()
        username_result = await session.execute(select(User).filter(User.username == username))
        username_user = username_result.scalars().first()
        if user and username_user and user.id != username_user.id:
            raise RuntimeError("The requested officer username and email belong to different users.")
        user = user or username_user
        if not user:
            print("Creating demo officer user in database...")
            user = User(
                username=username,
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.OFFICER,
                account_status=AccountStatus.ACTIVE,
                is_active=True,
                is_verified=True,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            print(f"Created user with ID: {user.id}")
        else:
            user.username = username
            user.email = email
            user.hashed_password = hash_password(password)
            user.role = UserRole.OFFICER
            user.account_status = AccountStatus.ACTIVE
            user.is_active = True
            user.is_verified = True
            await session.commit()
            print(f"Demo officer user already exists with ID: {user.id}")

        # Generate Token
        token_data = {"sub": str(user.id), "role": user.role.value}
        token = create_access_token(token_data)
        print("\n=== COPY YOUR DEVELOPER JWT ACCESS TOKEN BELOW ===")
        print(token)
        print("==================================================\n")
    
    # Dispose connection pool to allow script to exit clean
    await engine.dispose()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Provision a development officer account and access token.")
    parser.add_argument("--username", default="demo_officer")
    parser.add_argument("--email", default="officer@nagardrishti.gov.in")
    parser.add_argument("--password", default=os.getenv("DEV_OFFICER_PASSWORD", "officer123"))
    args = parser.parse_args()
    asyncio.run(main(args.username, args.email, args.password))
