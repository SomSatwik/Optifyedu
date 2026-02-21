
import pytest
from unittest.mock import MagicMock, patch, ANY
from services.indexing import IndexingService
from models.data_models import PageText, Chunk, ChunkWithEmbedding

@pytest.fixture
def mock_tokenizer():
    tokenizer = MagicMock()
    # Mock encoding: string -> list of chars (as integers)
    # Mock decoding: list of integers -> string
    tokenizer.encode.side_effect = lambda text: [ord(c) for c in text]
    tokenizer.decode.side_effect = lambda tokens: "".join([chr(t) for t in tokens])
    return tokenizer

@patch("services.indexing.tiktoken")
@patch("services.indexing.genai")
def test_chunking_logic_with_mock_tokenizer(mock_genai, mock_tiktoken, mock_tokenizer):
    """Test chunking logic with a deterministic mock tokenizer"""
    # Setup service with mock tokenizer (avoid real tiktoken)
    service = IndexingService(api_key="fake")
    service.tokenizer = mock_tokenizer
    
    # Create text with distinct characters for easy verification
    # Use 1500 chars to test chunking with valid chunk_size (500-800)
    text = "".join([chr(65 + (i % 26)) for i in range(1500)])  # A..Z repeated
    pages = [PageText(page_number=1, text=text)]
    
    # Use valid chunk_size=600, overlap=100
    chunks = service.chunk_text(
        pages=pages,
        subject_name="Sub",
        course_id="C1",
        institution_id="I1",
        chunk_size=600,
        overlap=100
    )
    
    # Expected chunks with 1500 tokens, chunk_size=600, overlap=100:
    # Chunk 0: 0-600 (600 tokens)
    # Chunk 1: 500-1100 (600 tokens) - starts at 600-100=500
    # Chunk 2: 1000-1500 (500 tokens) - starts at 1100-100=1000
    # Total: 3 chunks
    assert len(chunks) == 3
    
    c0 = chunks[0]
    c1 = chunks[1]
    
    # Verify c0 length (1 char = 1 token in mock)
    assert len(c0.text) == 600
    
    # Verify overlap between c0 and c1
    # c0: 0-600, c1: 500-1100
    # Overlap is 500-600 (100 tokens)
    assert c0.text[-100:] == c1.text[:100]
    
    # Verify metadata
    assert c0.page_number == 1
    assert c0.subject_name == "Sub"
    assert c0.course_id == "C1"
    assert c0.institution_id == "I1"
    
@patch("services.indexing.genai")
def test_generate_embeddings_mock(mock_genai):
    """Test embedding generation calls Gemini API correctly"""
    service = IndexingService(api_key="fake")
    
    # Mock response
    mock_genai.embed_content.return_value = {
        'embedding': [[0.1, 0.2] for _ in range(2)]
    }
    
    chunks = [
        Chunk("text1", 1, 0, "S", "C", "I"),
        Chunk("text2", 1, 1, "S", "C", "I")
    ]
    
    result = service.generate_embeddings(chunks)
    
    assert len(result) == 2
    assert result[0].embedding == [0.1, 0.2]
    assert mock_genai.embed_content.called

@patch("services.indexing.PyPDF2")
def test_extract_text_mock(mock_pypdf):
    """Test PDF text extraction calls PyPDF2"""
    service = IndexingService(api_key="fake")
    
    # Mock PDF reader
    mock_reader = MagicMock()
    mock_reader.is_encrypted = False  # Add this to prevent encryption check from failing
    page1 = MagicMock()
    page1.extract_text.return_value = "Page 1 Content"
    mock_reader.pages = [page1]
    mock_pypdf.PdfReader.return_value = mock_reader
    
    pdf_bytes = b"%PDF-1.4..."
    pages = service.extract_text(pdf_bytes)
    
    assert len(pages) == 1
    assert pages[0].text == "Page 1 Content"
    assert pages[0].page_number == 1

@patch("services.indexing.chromadb")
def test_store_chunks_mock(mock_chromadb):
    """Test chunks storage calls ChromaDB correctly"""
    service = IndexingService(api_key="fake")
    service.chroma_client = MagicMock()
    collection = MagicMock()
    service.chroma_client.get_or_create_collection.return_value = collection
    
    chunks = [ChunkWithEmbedding("text", 1, 0, "S", "C", "I", embedding=[0.1, 0.2])]
    service.store_chunks(chunks, "course_123")
    
    assert collection.add.called
    args = collection.add.call_args[1]
    assert len(args['ids']) == 1
    assert args['embeddings'] == [[0.1, 0.2]]
    assert args['metadatas'][0]['page_number'] == 1

def test_process_pdf_integration_mock():
    """Test full PDF processing workflow with mocked steps"""
    service = IndexingService(api_key="fake")
    
    # Mock internal methods to isolate workflow logic
    service.extract_text = MagicMock(return_value=[PageText(1, "text")])
    service.chunk_text = MagicMock(return_value=[Chunk("text", 1, 0, "S", "C", "I")])
    service.generate_embeddings = MagicMock(return_value=[ChunkWithEmbedding("text", 1, 0, "S", "C", "I", embedding=[0.1])])
    service.store_chunks = MagicMock()
    
    result = service.process_pdf(b"pdf", "Subject", "CourseID", "InstID")
    
    assert result.success is True
    assert result.chunk_count == 1
    assert result.collection_id == "course_CourseID"
    
    service.extract_text.assert_called_once()
    service.chunk_text.assert_called_once()
    service.generate_embeddings.assert_called_once()
    service.store_chunks.assert_called_once()


@patch("services.indexing.genai")
@patch("services.indexing.time")
def test_generate_embeddings_retry_on_rate_limit(mock_time, mock_genai):
    """Test that embedding generation retries on rate limit errors with exponential backoff"""
    service = IndexingService(api_key="fake")
    
    # Mock rate limit error on first two attempts, success on third
    mock_genai.embed_content.side_effect = [
        Exception("Rate limit exceeded (429)"),
        Exception("Service unavailable (503)"),
        {'embedding': [[0.1, 0.2]]}
    ]
    
    chunks = [Chunk("text1", 1, 0, "S", "C", "I")]
    
    result = service.generate_embeddings(chunks)
    
    # Should succeed after retries
    assert len(result) == 1
    assert result[0].embedding == [0.1, 0.2]
    
    # Verify exponential backoff: sleep(1), sleep(2)
    assert mock_time.sleep.call_count == 2
    mock_time.sleep.assert_any_call(1)  # First retry delay
    mock_time.sleep.assert_any_call(2)  # Second retry delay (exponential)
    
    # Verify API was called 3 times
    assert mock_genai.embed_content.call_count == 3


@patch("services.indexing.genai")
def test_generate_embeddings_fails_after_max_retries(mock_genai):
    """Test that embedding generation fails after max retries"""
    service = IndexingService(api_key="fake")
    
    # Mock persistent rate limit error
    mock_genai.embed_content.side_effect = Exception("Rate limit exceeded (429)")
    
    chunks = [Chunk("text1", 1, 0, "S", "C", "I")]
    
    # Should raise after 3 attempts
    with pytest.raises(Exception, match="Rate limit exceeded"):
        service.generate_embeddings(chunks)
    
    # Verify API was called 3 times (max retries)
    assert mock_genai.embed_content.call_count == 3


@patch("services.indexing.genai")
def test_generate_embeddings_no_retry_on_non_retryable_error(mock_genai):
    """Test that non-retryable errors fail immediately without retry"""
    service = IndexingService(api_key="fake")
    
    # Mock non-retryable error (e.g., invalid API key)
    mock_genai.embed_content.side_effect = Exception("Invalid API key")
    
    chunks = [Chunk("text1", 1, 0, "S", "C", "I")]
    
    # Should fail immediately
    with pytest.raises(Exception, match="Invalid API key"):
        service.generate_embeddings(chunks)
    
    # Verify API was called only once (no retries)
    assert mock_genai.embed_content.call_count == 1


@patch("services.indexing.genai")
def test_generate_embeddings_batch_size_100(mock_genai):
    """Test that embeddings are generated in batches of 100"""
    service = IndexingService(api_key="fake")
    
    # Mock successful response
    def mock_embed(model, content, task_type, title):
        return {'embedding': [[0.1, 0.2] for _ in content]}
    
    mock_genai.embed_content.side_effect = mock_embed
    
    # Create 250 chunks to test batching
    chunks = [Chunk(f"text{i}", 1, i, "S", "C", "I") for i in range(250)]
    
    result = service.generate_embeddings(chunks)
    
    # Should process all chunks
    assert len(result) == 250
    
    # Should make 3 API calls: 100, 100, 50
    assert mock_genai.embed_content.call_count == 3
    
    # Verify batch sizes
    call_args_list = mock_genai.embed_content.call_args_list
    assert len(call_args_list[0][1]['content']) == 100  # First batch
    assert len(call_args_list[1][1]['content']) == 100  # Second batch
    assert len(call_args_list[2][1]['content']) == 50   # Third batch
