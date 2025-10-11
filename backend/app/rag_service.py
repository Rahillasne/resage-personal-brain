import os
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
import chromadb
from chromadb.config import Settings
from langchain.embeddings import OpenAIEmbeddings
from langchain.llms import OpenAI
from langchain.chains import RetrievalQA
from langchain.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document as LangchainDocument
from langchain.prompts import PromptTemplate
from langchain.chains.summarize import load_summarize_chain
from langchain.docstore.document import Document as LangchainDoc

from .models import Document, ChatMessage, ResearchNote
from .database import get_database

class RAGService:
    def __init__(self):
        self.embeddings = None
        self.llm = None
        self.vectorstore = None
        self.chroma_client = None
        self.collection_name = "resage_documents"
        
    async def initialize(self):
        """Initialize the RAG service with OpenAI and ChromaDB"""
        try:
            # Initialize OpenAI components
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                raise Exception("OPENAI_API_KEY not found in environment variables")
            
            self.embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
            self.llm = OpenAI(
                openai_api_key=openai_api_key,
                temperature=0.1,
                max_tokens=1000
            )
            
            # Initialize ChromaDB
            self.chroma_client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory="./chroma_db"
            ))
            
            # Get or create collection
            try:
                self.collection = self.chroma_client.get_collection(self.collection_name)
            except:
                self.collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            
            print("✅ RAG Service initialized successfully")
            
        except Exception as e:
            print(f"❌ Failed to initialize RAG Service: {e}")
            raise
    
    async def add_documents(self, documents: List[Document]):
        """Add documents to the vector database"""
        try:
            for doc in documents:
                # Store document metadata in MongoDB
                db = await get_database()
                await db.documents.insert_one(doc.dict())
                
                # Add chunks to ChromaDB
                for i, chunk in enumerate(doc.chunks):
                    chunk_id = f"{doc.id}_chunk_{i}"
                    self.collection.add(
                        documents=[chunk],
                        metadatas=[{
                            "document_id": doc.id,
                            "document_title": doc.title,
                            "source": doc.source,
                            "source_type": doc.source_type,
                            "chunk_index": i,
                            "created_at": doc.created_at.isoformat()
                        }],
                        ids=[chunk_id]
                    )
            
            print(f"✅ Added {len(documents)} documents to vector database")
            
        except Exception as e:
            print(f"❌ Failed to add documents: {e}")
            raise
    
    async def chat(self, query: str) -> Dict[str, Any]:
        """Chat with documents using RAG"""
        try:
            # Retrieve relevant chunks
            results = self.collection.query(
                query_texts=[query],
                n_results=5
            )
            
            if not results['documents'] or not results['documents'][0]:
                return {
                    "answer": "I couldn't find any relevant information in your documents. Please upload some research materials first.",
                    "sources": [],
                    "metadata": {}
                }
            
            # Prepare context from retrieved chunks
            context_chunks = []
            sources = []
            
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                context_chunks.append(doc)
                sources.append({
                    "title": metadata['document_title'],
                    "source": metadata['source'],
                    "source_type": metadata['source_type'],
                    "relevance_score": results['distances'][0][i] if 'distances' in results else 0
                })
            
            context = "\n\n".join(context_chunks)
            
            # Create prompt for RAG
            prompt_template = """You are ReSage, an AI research assistant. Use the following research documents to answer the user's question. Always cite your sources and provide specific information from the documents.

Research Context:
{context}

Question: {question}

Instructions:
1. Answer based only on the provided research context
2. Cite specific sources when making claims
3. If the information isn't in the context, say so clearly
4. Provide detailed, helpful answers

Answer:"""

            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Generate response
            formatted_prompt = prompt.format(context=context, question=query)
            response = self.llm(formatted_prompt)
            
            return {
                "answer": response,
                "sources": sources,
                "metadata": {
                    "chunks_used": len(context_chunks),
                    "query": query
                }
            }
            
        except Exception as e:
            print(f"❌ Chat failed: {e}")
            raise Exception(f"Failed to process chat query: {str(e)}")
    
    async def generate_notes(self, topic: str) -> Dict[str, Any]:
        """Generate structured research notes for a topic"""
        try:
            # Search for relevant documents
            results = self.collection.query(
                query_texts=[topic],
                n_results=10
            )
            
            if not results['documents'] or not results['documents'][0]:
                return {
                    "notes": f"No relevant information found for topic: {topic}",
                    "sections": [],
                    "sources": []
                }
            
            # Prepare documents for summarization
            docs = []
            sources = []
            
            for i, doc_content in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                docs.append(LangchainDoc(page_content=doc_content, metadata=metadata))
                sources.append({
                    "title": metadata['document_title'],
                    "source": metadata['source'],
                    "source_type": metadata['source_type']
                })
            
            # Create summarization chain
            summary_chain = load_summarize_chain(
                self.llm,
                chain_type="map_reduce",
                return_intermediate_steps=True
            )
            
            # Generate summary
            summary_result = summary_chain({"input_documents": docs})
            
            # Create structured sections
            sections = [
                {
                    "title": "Overview",
                    "content": summary_result["output_text"]
                },
                {
                    "title": "Key Findings",
                    "content": self._extract_key_findings(docs)
                },
                {
                    "title": "Important Quotes",
                    "content": self._extract_important_quotes(docs)
                }
            ]
            
            return {
                "notes": summary_result["output_text"],
                "sections": sections,
                "sources": sources,
                "topic": topic
            }
            
        except Exception as e:
            print(f"❌ Note generation failed: {e}")
            raise Exception(f"Failed to generate notes: {str(e)}")
    
    def _extract_key_findings(self, docs: List[LangchainDoc]) -> str:
        """Extract key findings from documents"""
        findings_prompt = """Based on the following research documents, extract the 5 most important key findings:

Documents:
{context}

Key Findings:"""

        context = "\n\n".join([doc.page_content for doc in docs[:3]])  # Use top 3 docs
        prompt = findings_prompt.format(context=context)
        
        try:
            return self.llm(prompt)
        except:
            return "Key findings extraction failed."
    
    def _extract_important_quotes(self, docs: List[LangchainDoc]) -> str:
        """Extract important quotes from documents"""
        quotes_prompt = """Based on the following research documents, extract 3-5 important quotes that support the main arguments:

Documents:
{context}

Important Quotes:"""

        context = "\n\n".join([doc.page_content for doc in docs[:3]])
        prompt = quotes_prompt.format(context=context)
        
        try:
            return self.llm(prompt)
        except:
            return "Quote extraction failed."
    
    async def get_documents(self) -> List[Dict[str, Any]]:
        """Get list of all uploaded documents"""
        try:
            db = await get_database()
            documents = await db.documents.find({}).to_list(length=None)
            
            # Convert ObjectId to string for JSON serialization
            for doc in documents:
                doc['_id'] = str(doc['_id'])
            
            return documents
            
        except Exception as e:
            print(f"❌ Failed to get documents: {e}")
            raise
    
    async def delete_document(self, doc_id: str):
        """Delete a document and its chunks"""
        try:
            # Delete from MongoDB
            db = await get_database()
            await db.documents.delete_one({"id": doc_id})
            
            # Delete chunks from ChromaDB
            # Get all chunks for this document
            results = self.collection.get(where={"document_id": doc_id})
            if results['ids']:
                self.collection.delete(ids=results['ids'])
            
            print(f"✅ Deleted document {doc_id}")
            
        except Exception as e:
            print(f"❌ Failed to delete document: {e}")
            raise
