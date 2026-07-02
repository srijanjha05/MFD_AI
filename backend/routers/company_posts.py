from fastapi import APIRouter, HTTPException, Request

from backend.brand.company_post_feed import CompanyPostFeed
from backend.brand.follow_prompt_generator import FollowPromptGenerator
from backend.brand.similar_content_generator import SimilarContentGenerator

router = APIRouter()
_feed = CompanyPostFeed()

PLATFORM_LABELS = {
    "linkedin": "LinkedIn",
    "instagram": "Instagram",
    "twitter": "Twitter/X",
    "youtube": "YouTube",
}


def _with_label(post: dict) -> dict:
    post["platform_label"] = PLATFORM_LABELS.get(post["platform"], post["platform"])
    return post


@router.get("/company-posts/latest")
def get_latest(platform: str | None = None, limit: int = 10):
    posts = _feed.get_latest(limit=limit, platform=platform)
    return [_with_label(p) for p in posts]


@router.get("/company-posts/unprocessed")
def get_unprocessed():
    posts = _feed.get_unprocessed()
    return [_with_label(p) for p in posts]


@router.post("/company-posts")
async def create_post(request: Request):
    body = await request.json()

    required = ["platform", "post_theme", "post_summary"]
    missing = [f for f in required if not body.get(f)]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required fields: {', '.join(missing)}")

    post = _feed.add_post(
        platform=body["platform"],
        post_theme=body["post_theme"],
        post_summary=body["post_summary"],
        post_url=body.get("post_url"),
    )
    return _with_label(post)


@router.post("/company-posts/{post_id}/mark-processed")
def mark_processed(post_id: str):
    _feed.mark_processed(post_id)
    return {"post_id": post_id, "is_processed": True}


@router.post("/company-posts/{post_id}/generate-follow-prompts")
def generate_follow_prompts(post_id: str):
    post = _feed.get_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail=f"Company post '{post_id}' not found")

    generator = FollowPromptGenerator()
    return generator.run(post=post)


@router.post("/company-posts/{post_id}/generate-similar-content")
def generate_similar_content(post_id: str):
    post = _feed.get_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail=f"Company post '{post_id}' not found")

    generator = SimilarContentGenerator()
    return generator.run(post=post)
