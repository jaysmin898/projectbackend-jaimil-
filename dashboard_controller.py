from config.database import get_database
from utils.helpers import doc_to_dict


async def get_user_dashboard(current_user: dict) -> dict:
    """
    Returns the logged-in user's full profile including
    trainer name, assigned plans, macros, and progress data.
    """
    db = get_database()

    trainer_name = "Not Assigned"
    if current_user.get("trainer_id"):
        from bson import ObjectId

        try:
            trainer_doc = await db["users"].find_one(
                {"_id": ObjectId(current_user["trainer_id"])}
            )
            if trainer_doc:
                trainer_name = trainer_doc.get("name", "Not Assigned")
        except Exception:
            pass

    return {
        **{k: v for k, v in current_user.items() if k != "password_hash"},
        "trainer_name": trainer_name,
    }
