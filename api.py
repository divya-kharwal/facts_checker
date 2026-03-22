from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import logging
import os
from main import FactChecker, FactCheckResult, ProcessingMetrics
from config import VERIFIED_FACTS

app = FastAPI(
    title="Vernacular News Fact-Checker API",
    description="AI-powered fact-checking for vernacular news in multiple languages",
    version="1.0.0"
)

logger = logging.getLogger(__name__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fact_checker = FactChecker(VERIFIED_FACTS, use_hybrid_similarity=True)

global_metrics = {
    "total_requests": 0,
    "total_posts_checked": 0,
    "total_claims_checked": 0,
    "true_claims": 0,
    "false_claims": 0,
    "uncertain_claims": 0,
    "average_confidence": 0.0,
    "total_processing_time_seconds": 0.0,
}

class FactCheckRequest(BaseModel):
    
    posts: List[str]
    use_multiprocessing: bool = True

class FactCheckResponse(BaseModel):
    
    post: str
    claim: str
    verdict: str
    confidence: float
    matched_fact: str
    explanation: str
    similarity_score: float
    matched_keywords: List[str]
    has_negation: bool
    temporal_context: str
    similarity_method: str
    processing_time_ms: float

class MetricsResponse(BaseModel):
    
    total_requests: int
    total_posts_checked: int
    total_claims_checked: int
    true_claims: int
    false_claims: int
    uncertain_claims: int
    average_confidence: float
    total_processing_time_seconds: float
    requests_per_second: float

@app.post("/check", response_model=List[FactCheckResponse])
def check_posts(request: FactCheckRequest) -> List[FactCheckResponse]:
    
    if not request.posts:
        raise HTTPException(status_code=400, detail="Posts list cannot be empty")
    
    if len(request.posts) > 100:
        raise HTTPException(status_code=413, detail="Maximum 100 posts per request")
    
    try:
        logger.info(f"Checking {len(request.posts)} posts via API")
        
        results = fact_checker.check_posts(
            request.posts,
            use_multiprocessing=request.use_multiprocessing,
            show_metrics=False
        )
        
        if results is None:
            results = []
        
        update_global_metrics(results, len(request.posts))
        
        response_results = [
            FactCheckResponse(
                post=result.post,
                claim=result.claim,
                verdict=result.verdict,
                confidence=result.confidence,
                matched_fact=result.matched_fact,
                explanation=result.explanation,
                similarity_score=result.similarity_score,
                matched_keywords=result.matched_keywords,
                has_negation=result.has_negation,
                temporal_context=result.temporal_context,
                similarity_method=result.similarity_method,
                processing_time_ms=result.processing_time_ms,
            )
            for result in results
        ]
        
        logger.info(f"Successfully checked {len(response_results)} claims")
        return response_results
        
    except Exception as e:
        logger.error(f"Error checking posts: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/metrics", response_model=MetricsResponse)
def get_metrics() -> MetricsResponse:
    
    try:
        requests_per_second = 0.0
        if global_metrics["total_processing_time_seconds"] > 0:
            requests_per_second = global_metrics["total_requests"] / global_metrics["total_processing_time_seconds"]
        
        return MetricsResponse(
            total_requests=global_metrics["total_requests"],
            total_posts_checked=global_metrics["total_posts_checked"],
            total_claims_checked=global_metrics["total_claims_checked"],
            true_claims=global_metrics["true_claims"],
            false_claims=global_metrics["false_claims"],
            uncertain_claims=global_metrics["uncertain_claims"],
            average_confidence=global_metrics["average_confidence"],
            total_processing_time_seconds=global_metrics["total_processing_time_seconds"],
            requests_per_second=requests_per_second,
        )
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/health")
def health_check() -> Dict[str, str]:
    
    return {"status": "healthy", "service": "fact-checker-api"}

def update_global_metrics(results: List[FactCheckResult], num_posts: int) -> None:
    
    global_metrics["total_requests"] += 1
    global_metrics["total_posts_checked"] += num_posts
    global_metrics["total_claims_checked"] += len(results)
    
    for result in results:
        if result.verdict == "TRUE":
            global_metrics["true_claims"] += 1
        elif result.verdict == "FALSE":
            global_metrics["false_claims"] += 1
        else:
            global_metrics["uncertain_claims"] += 1
    
    total_confidence = sum(r.confidence for r in results) if results else 0
    global_metrics["average_confidence"] = (
        total_confidence / len(results) if results else 0
    )
    
    total_time = sum(r.processing_time_ms for r in results) if results else 0
    global_metrics["total_processing_time_seconds"] += total_time / 1000

@app.get("/", include_in_schema=False)
def root_handler():
    
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Welcome to Fact Checker API", "docs": "/docs"}

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
