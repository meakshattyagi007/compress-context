import asyncio
from fastapi import APIRouter, HTTPException, status
from app.models.schemas import CompressRequest, CompressResponse
from app.services.compressor import compressor_service

router = APIRouter()

@router.post("/compress", response_model=CompressResponse, status_code=status.HTTP_200_OK)
async def compress_prompt(request: CompressRequest):
    """
    Compresses a massive input prompt to meet a target compression ratio.
    
    The route runs the CPU-heavy text cleaning and semantic similarity calculations 
    in a thread pool to avoid blocking the main asyncio event loop.
    """
    try:
        loop = asyncio.get_running_loop()
        # Offload the heavy computation to a worker thread
        result = await loop.run_in_executor(
            None,
            compressor_service.compress,
            request.text,
            request.target_compression_ratio
        )
        return CompressResponse(**result)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(val_err)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during compression: {str(e)}"
        )
