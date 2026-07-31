import uvicorn

from ai_interview_platform.main import app


def run() -> None:
    uvicorn.run(
        "ai_interview_platform.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    run()
