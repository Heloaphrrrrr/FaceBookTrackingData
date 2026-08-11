from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "data" / "sample"


PAGES = [
    {
        "page_id": "page_001",
        "page_name": "MiuShop Online",
        "category": "thoi_trang",
        "fan_count": 18500,
        "created_at": "2025-01-05T08:00:00",
        "last_synced_at": "2026-07-11T08:00:00",
    },
    {
        "page_id": "page_002",
        "page_name": "TechCare Store",
        "category": "dien_tu",
        "fan_count": 24300,
        "created_at": "2024-09-12T09:30:00",
        "last_synced_at": "2026-07-11T08:00:00",
    },
    {
        "page_id": "page_003",
        "page_name": "Glow Beauty VN",
        "category": "my_pham",
        "fan_count": 31750,
        "created_at": "2024-06-20T10:15:00",
        "last_synced_at": "2026-07-11T08:00:00",
    },
]


POST_TEMPLATES = [
    {
        "message": "Flash sale cuối tuần, giảm 30% cho đơn từ 299k. Comment mã sản phẩm để shop tư vấn nha!",
        "post_type": "image",
        "topic_seed": "khuyen_mai",
        "sentiment_seed": "positive",
    },
    {
        "message": "Thông báo lịch giao hàng tuần này: khu vực nội thành có thể nhận trong 24h.",
        "post_type": "text",
        "topic_seed": "giao_hang",
        "sentiment_seed": "neutral",
    },
    {
        "message": "Ra mắt bộ sưu tập mới, chất liệu nhẹ và dễ phối đồ cho mùa hè.",
        "post_type": "video",
        "topic_seed": "san_pham_moi",
        "sentiment_seed": "positive",
    },
    {
        "message": "Shop cập nhật chính sách đổi trả trong 7 ngày nếu sản phẩm lỗi từ nhà bán.",
        "post_type": "link",
        "topic_seed": "doi_tra",
        "sentiment_seed": "neutral",
    },
    {
        "message": "Xin lỗi khách hàng vì một số đơn bị giao chậm do quá tải vận chuyển, shop đang xử lý từng đơn.",
        "post_type": "text",
        "topic_seed": "giao_hang_cham",
        "sentiment_seed": "negative",
        "is_anomaly_seed": 1,
    },
]


COMMENT_BANK = {
    "positive": [
        "Sản phẩm đẹp, đóng gói kỹ, giao nhanh quá shop ơi 😍",
        "Mình mua lần 2 rồi, chất lượng vẫn ổn áp nha",
        "sp ok, shop tu van nhanh, se ung ho tiep",
        "Màu bên ngoài giống hình, mặc lên rất xinh",
        "Shop phản hồi nhanh, xử lý đơn rất chuyên nghiệp",
    ],
    "neutral": [
        "shop oi con size M ko?",
        "Bao giờ có thêm màu đen vậy ạ?",
        "Mình đã inbox, shop kiểm tra giúp nhé",
        "Có áp mã giảm giá cho đơn này không?",
        "Sản phẩm này dùng được cho da dầu không shop?",
    ],
    "negative": [
        "Mình đặt 5 ngày rồi vẫn chưa nhận được hàng 😡",
        "Sản phẩm bị lỗi, nhắn shop chưa thấy phản hồi",
        "Giao hang cham qua, minh ko nhan dc hang",
        "Màu thực tế khác hình, hơi thất vọng",
        "Đóng gói chưa kỹ nên hộp bị móp khi nhận",
    ],
}


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def engagement_score(row: dict[str, int]) -> float:
    return (
        row["like_count"]
        + 2 * row["comment_count"]
        + 3 * row["share_count"]
        + 1.5 * row["love_count"]
        + 2 * row["haha_count"]
        + 2 * row["wow_count"]
        + 2.5 * row["sad_count"]
        + 3 * row["angry_count"]
    )


def build_posts() -> list[dict[str, object]]:
    base_time = datetime(2026, 6, 20, 8, 0, 0)
    posts: list[dict[str, object]] = []
    post_index = 1

    for page in PAGES:
        for cycle in range(4):
            for template_index, template in enumerate(POST_TEMPLATES):
                created_time = base_time + timedelta(
                    days=post_index,
                    hours=(template_index * 3 + cycle) % 14,
                )
                is_anomaly = int(template.get("is_anomaly_seed", 0))
                counts = {
                    "like_count": 45 + post_index * 7 + template_index * 5 + cycle * 4,
                    "love_count": 8 + template_index * 3 + cycle,
                    "haha_count": 3 + template_index + (cycle % 3),
                    "wow_count": 2 + (post_index % 4),
                    "sad_count": 2 + is_anomaly * (18 + cycle * 3),
                    "angry_count": 1 + is_anomaly * (24 + cycle * 4),
                    "comment_count": 15,
                    "share_count": 4 + template_index * 2 + cycle + is_anomaly * 8,
                }
                post_id = f"post_{post_index:03d}"
                message = template["message"]
                if cycle:
                    message = f"{message} Đợt {cycle + 1} trong tháng."
                posts.append(
                    {
                        "post_id": post_id,
                        "page_id": page["page_id"],
                        "message": message,
                        "post_type": template["post_type"],
                        "created_time": created_time.isoformat(),
                        **counts,
                        "permalink_url": f"https://facebook.com/{page['page_id']}/posts/{post_id}",
                        "engagement_score": round(engagement_score(counts), 2),
                        "sentiment_seed": template["sentiment_seed"],
                        "topic_seed": template["topic_seed"],
                        "is_anomaly_seed": is_anomaly,
                    }
                )
                post_index += 1

    return posts


def choose_label(post: dict[str, object], comment_index: int) -> str:
    if int(post["is_anomaly_seed"]) == 1:
        pattern = ["negative", "negative", "negative", "neutral", "positive"]
    elif post["sentiment_seed"] == "positive":
        pattern = ["positive", "positive", "neutral", "positive", "negative"]
    elif post["sentiment_seed"] == "negative":
        pattern = ["negative", "neutral", "negative", "positive", "negative"]
    else:
        pattern = ["neutral", "positive", "neutral", "negative", "neutral"]
    return pattern[comment_index % len(pattern)]


def build_comments(posts: list[dict[str, object]]) -> list[dict[str, object]]:
    comments: list[dict[str, object]] = []
    comment_index = 1

    for post in posts:
        post_time = datetime.fromisoformat(str(post["created_time"]))
        for local_index in range(15):
            label = choose_label(post, local_index)
            bank = COMMENT_BANK[label]
            message = bank[(local_index + len(str(post["post_id"]))) % len(bank)]
            created_time = post_time + timedelta(minutes=12 * (local_index + 1))
            is_reply = int(local_index in {5, 11})
            parent_comment_id = (
                f"cmt_{comment_index - 1:04d}" if is_reply and comment_index > 1 else ""
            )
            comments.append(
                {
                    "comment_id": f"cmt_{comment_index:04d}",
                    "post_id": post["post_id"],
                    "message": message,
                    "created_time": created_time.isoformat(),
                    "like_count": (local_index * 2 + len(label)) % 17,
                    "parent_comment_id": parent_comment_id,
                    "is_reply": is_reply,
                    "sentiment_seed": label,
                    "topic_seed": post["topic_seed"],
                    "is_anomaly_seed": int(post["is_anomaly_seed"]) if label == "negative" else 0,
                }
            )
            comment_index += 1

    return comments


def main() -> None:
    posts = build_posts()
    comments = build_comments(posts)

    write_csv(
        SAMPLE_DIR / "pages.csv",
        PAGES,
        ["page_id", "page_name", "category", "fan_count", "created_at", "last_synced_at"],
    )
    write_csv(
        SAMPLE_DIR / "posts.csv",
        posts,
        [
            "post_id",
            "page_id",
            "message",
            "post_type",
            "created_time",
            "like_count",
            "love_count",
            "haha_count",
            "wow_count",
            "sad_count",
            "angry_count",
            "comment_count",
            "share_count",
            "permalink_url",
            "engagement_score",
            "sentiment_seed",
            "topic_seed",
            "is_anomaly_seed",
        ],
    )
    write_csv(
        SAMPLE_DIR / "comments.csv",
        comments,
        [
            "comment_id",
            "post_id",
            "message",
            "created_time",
            "like_count",
            "parent_comment_id",
            "is_reply",
            "sentiment_seed",
            "topic_seed",
            "is_anomaly_seed",
        ],
    )
    print(f"Generated {len(PAGES)} pages, {len(posts)} posts, {len(comments)} comments.")


if __name__ == "__main__":
    main()
