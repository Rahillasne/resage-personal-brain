import os
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import chromadb
from chromadb.config import Settings
from langchain.embeddings import OpenAIEmbeddings
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains.summarize import load_summarize_chain
from langchain.docstore.document import Document as LangchainDoc

from .models import (
    PersonalMemory, PersonalGoal, PersonalTask, ConversationMemory,
    MemoryQuery, MemoryInsight, PersonalDashboard, MemoryType, Priority, GoalStatus
)
from .database import get_database

class PersonalMemoryService:
    def __init__(self):
        self.embeddings = None
        self.llm = None
        self.chroma_client = None
        self.collection_name = "personal_memories"
        
    async def initialize(self):
        """Initialize the personal memory service"""
        try:
            # Initialize OpenAI components
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                raise Exception("OPENAI_API_KEY not found in environment variables")
            
            self.embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
            self.llm = OpenAI(
                openai_api_key=openai_api_key,
                temperature=0.3,
                max_tokens=1000
            )
            
            # Initialize ChromaDB for memory storage
            self.chroma_client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory="./personal_memory_db"
            ))
            
            # Get or create collection
            try:
                self.collection = self.chroma_client.get_collection(self.collection_name)
            except:
                self.collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            
            print("✅ Personal Memory Service initialized successfully")
            
        except Exception as e:
            print(f"❌ Failed to initialize Personal Memory Service: {e}")
            raise
    
    async def add_memory(self, memory: PersonalMemory) -> str:
        """Add a personal memory to the system"""
        try:
            # Store in MongoDB
            db = await get_database()
            memory_dict = memory.dict()
            await db.personal_memories.insert_one(memory_dict)
            
            # Add to vector database for semantic search
            self.collection.add(
                documents=[memory.content],
                metadatas=[{
                    "memory_id": memory.id,
                    "type": memory.type.value,
                    "title": memory.title or "",
                    "tags": ",".join(memory.tags),
                    "priority": memory.priority.value,
                    "created_at": memory.created_at.isoformat(),
                    "context": str(memory.context)
                }],
                ids=[memory.id]
            )
            
            # Generate embeddings for better retrieval
            if memory.embeddings is None:
                memory.embeddings = await self._generate_embeddings(memory.content)
                await db.personal_memories.update_one(
                    {"id": memory.id},
                    {"$set": {"embeddings": memory.embeddings}}
                )
            
            print(f"✅ Added memory: {memory.title or memory.content[:50]}...")
            return memory.id
            
        except Exception as e:
            print(f"❌ Failed to add memory: {e}")
            raise
    
    async def add_goal(self, goal: PersonalGoal) -> str:
        """Add a personal goal"""
        try:
            db = await get_database()
            goal_dict = goal.dict()
            await db.personal_goals.insert_one(goal_dict)
            
            # Also store as a memory for retrieval
            memory = PersonalMemory(
                id=goal.id,
                type=MemoryType.GOAL,
                content=f"Goal: {goal.title}\nDescription: {goal.description}",
                title=goal.title,
                tags=["goal", goal.status.value],
                priority=goal.priority,
                created_at=goal.created_at,
                updated_at=goal.updated_at,
                context={"goal_id": goal.id, "target_date": goal.target_date.isoformat() if goal.target_date else None}
            )
            await self.add_memory(memory)
            
            print(f"✅ Added goal: {goal.title}")
            return goal.id
            
        except Exception as e:
            print(f"❌ Failed to add goal: {e}")
            raise
    
    async def add_task(self, task: PersonalTask) -> str:
        """Add a personal task"""
        try:
            db = await get_database()
            task_dict = task.dict()
            await db.personal_tasks.insert_one(task_dict)
            
            # Also store as a memory
            memory = PersonalMemory(
                id=task.id,
                type=MemoryType.TASK,
                content=f"Task: {task.title}\nDescription: {task.description}",
                title=task.title,
                tags=["task", "pending" if not task.completed else "completed"],
                priority=task.priority,
                created_at=task.created_at,
                updated_at=task.updated_at,
                context={"task_id": task.id, "due_date": task.due_date.isoformat() if task.due_date else None}
            )
            await self.add_memory(memory)
            
            print(f"✅ Added task: {task.title}")
            return task.id
            
        except Exception as e:
            print(f"❌ Failed to add task: {e}")
            raise
    
    async def query_memories(self, query: MemoryQuery) -> List[PersonalMemory]:
        """Query memories using semantic search"""
        try:
            # Search in vector database
            results = self.collection.query(
                query_texts=[query.query],
                n_results=query.limit,
                where=self._build_filter_conditions(query)
            )
            
            if not results['documents'] or not results['documents'][0]:
                return []
            
            # Get full memory objects from MongoDB
            db = await get_database()
            memory_ids = [metadata['memory_id'] for metadata in results['metadatas'][0]]
            
            memories = []
            for memory_doc in await db.personal_memories.find({"id": {"$in": memory_ids}}).to_list(length=None):
                memories.append(PersonalMemory(**memory_doc))
            
            return memories
            
        except Exception as e:
            print(f"❌ Failed to query memories: {e}")
            raise
    
    async def chat_with_memory(self, user_message: str) -> Dict[str, Any]:
        """Chat with the personal memory system"""
        try:
            # First, find relevant memories
            memory_query = MemoryQuery(query=user_message, limit=5)
            relevant_memories = await self.query_memories(memory_query)
            
            # Build context from memories
            context = self._build_memory_context(relevant_memories)
            
            # Create conversation memory
            conversation_id = str(uuid.uuid4())
            
            # Generate AI response using context
            prompt_template = """You are ReSage, a personal "Second Brain" assistant. You have access to the user's personal memories, goals, and experiences. Use this context to provide helpful, personalized responses.

Personal Context:
{context}

User Message: {message}

Instructions:
1. Use the personal context to provide relevant, personalized responses
2. Reference specific memories when appropriate
3. Be helpful and supportive
4. If the user mentions new information, acknowledge it
5. Suggest follow-up actions or questions when helpful

Response:"""

            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "message"]
            )
            
            formatted_prompt = prompt.format(context=context, message=user_message)
            ai_response = self.llm(formatted_prompt)
            
            # Store conversation memory
            conversation = ConversationMemory(
                id=conversation_id,
                user_message=user_message,
                ai_response=ai_response,
                timestamp=datetime.now(),
                context_summary=self._summarize_context(relevant_memories),
                topics_discussed=self._extract_topics(user_message, ai_response),
                insights_extracted=self._extract_insights(user_message, ai_response)
            )
            
            await self._store_conversation(conversation)
            
            return {
                "response": ai_response,
                "relevant_memories": [mem.dict() for mem in relevant_memories],
                "conversation_id": conversation_id,
                "insights": conversation.insights_extracted
            }
            
        except Exception as e:
            print(f"❌ Chat failed: {e}")
            raise Exception(f"Failed to process chat: {str(e)}")
    
    async def get_dashboard_data(self) -> PersonalDashboard:
        """Get dashboard data for the user"""
        try:
            db = await get_database()
            
            # Get recent memories
            recent_memories = []
            for doc in await db.personal_memories.find().sort("created_at", -1).limit(10).to_list(length=None):
                recent_memories.append(PersonalMemory(**doc))
            
            # Get active goals
            active_goals = []
            for doc in await db.personal_goals.find({"status": {"$in": ["not_started", "in_progress"]}}).to_list(length=None):
                active_goals.append(PersonalGoal(**doc))
            
            # Get pending tasks
            pending_tasks = []
            for doc in await db.personal_tasks.find({"completed": False}).sort("due_date", 1).limit(10).to_list(length=None):
                pending_tasks.append(PersonalTask(**doc))
            
            # Generate insights
            insights = await self._generate_insights()
            
            # Calculate stats
            memory_stats = await self._calculate_memory_stats()
            goal_progress = await self._calculate_goal_progress()
            
            return PersonalDashboard(
                recent_memories=recent_memories,
                active_goals=active_goals,
                pending_tasks=pending_tasks,
                insights=insights,
                memory_stats=memory_stats,
                goal_progress=goal_progress
            )
            
        except Exception as e:
            print(f"❌ Failed to get dashboard data: {e}")
            raise
    
    def _build_filter_conditions(self, query: MemoryQuery) -> Dict[str, Any]:
        """Build filter conditions for ChromaDB query"""
        conditions = {}
        
        if query.memory_types:
            conditions["type"] = {"$in": [t.value for t in query.memory_types]}
        
        if query.tags:
            # ChromaDB doesn't support complex tag filtering, so we'll handle this in post-processing
            pass
        
        return conditions
    
    def _build_memory_context(self, memories: List[PersonalMemory]) -> str:
        """Build context string from memories"""
        if not memories:
            return "No relevant memories found."
        
        context_parts = []
        for memory in memories:
            context_parts.append(f"[{memory.type.value.upper()}] {memory.title or 'Untitled'}")
            context_parts.append(f"Created: {memory.created_at.strftime('%Y-%m-%d')}")
            context_parts.append(f"Content: {memory.content}")
            if memory.tags:
                context_parts.append(f"Tags: {', '.join(memory.tags)}")
            context_parts.append("---")
        
        return "\n".join(context_parts)
    
    def _summarize_context(self, memories: List[PersonalMemory]) -> str:
        """Summarize the context of relevant memories"""
        if not memories:
            return "No context available."
        
        memory_types = [mem.type.value for mem in memories]
        topics = []
        for mem in memories:
            topics.extend(mem.tags)
        
        return f"Discussed {len(memories)} memories of types: {', '.join(set(memory_types))}. Topics: {', '.join(set(topics))}"
    
    def _extract_topics(self, user_message: str, ai_response: str) -> List[str]:
        """Extract topics from conversation"""
        # Simple topic extraction - could be enhanced with NLP
        topics = []
        text = f"{user_message} {ai_response}".lower()
        
        topic_keywords = {
            "work": ["work", "job", "career", "project", "meeting"],
            "health": ["health", "exercise", "diet", "doctor", "fitness"],
            "personal": ["family", "friends", "relationship", "personal"],
            "goals": ["goal", "plan", "target", "objective", "achieve"],
            "ideas": ["idea", "thought", "concept", "brainstorm"]
        }
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in text for keyword in keywords):
                topics.append(topic)
        
        return topics
    
    def _extract_insights(self, user_message: str, ai_response: str) -> List[str]:
        """Extract insights from conversation"""
        insights = []
        
        # Look for patterns in the conversation
        if "goal" in user_message.lower() or "plan" in user_message.lower():
            insights.append("User is discussing goals and planning")
        
        if "remember" in user_message.lower() or "forgot" in user_message.lower():
            insights.append("User is trying to recall information")
        
        if "idea" in user_message.lower() or "thought" in user_message.lower():
            insights.append("User is sharing new ideas or thoughts")
        
        return insights
    
    async def _store_conversation(self, conversation: ConversationMemory):
        """Store conversation in database"""
        try:
            db = await get_database()
            await db.conversations.insert_one(conversation.dict())
        except Exception as e:
            print(f"❌ Failed to store conversation: {e}")
    
    async def _generate_embeddings(self, text: str) -> List[float]:
        """Generate embeddings for text"""
        try:
            return await self.embeddings.aembed_query(text)
        except Exception as e:
            print(f"❌ Failed to generate embeddings: {e}")
            return []
    
    async def _generate_insights(self) -> List[MemoryInsight]:
        """Generate insights from user's data"""
        insights = []
        
        try:
            db = await get_database()
            
            # Get recent memories for analysis
            recent_memories = []
            for doc in await db.personal_memories.find().sort("created_at", -1).limit(50).to_list(length=None):
                recent_memories.append(PersonalMemory(**doc))
            
            if len(recent_memories) >= 5:
                # Generate pattern insights
                memory_types = [mem.type.value for mem in recent_memories]
                type_counts = {}
                for mem_type in memory_types:
                    type_counts[mem_type] = type_counts.get(mem_type, 0) + 1
                
                most_common_type = max(type_counts, key=type_counts.get)
                insights.append(MemoryInsight(
                    id=str(uuid.uuid4()),
                    insight_type="pattern",
                    content=f"You've been focusing on {most_common_type}s recently ({type_counts[most_common_type]} in the last 50 memories)",
                    confidence=0.8,
                    related_memories=[mem.id for mem in recent_memories if mem.type.value == most_common_type],
                    created_at=datetime.now()
                ))
            
        except Exception as e:
            print(f"❌ Failed to generate insights: {e}")
        
        return insights
    
    async def _calculate_memory_stats(self) -> Dict[str, Any]:
        """Calculate memory statistics"""
        try:
            db = await get_database()
            
            total_memories = await db.personal_memories.count_documents({})
            total_goals = await db.personal_goals.count_documents({})
            total_tasks = await db.personal_tasks.count_documents({})
            completed_tasks = await db.personal_tasks.count_documents({"completed": True})
            
            return {
                "total_memories": total_memories,
                "total_goals": total_goals,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "task_completion_rate": completed_tasks / total_tasks if total_tasks > 0 else 0
            }
        except Exception as e:
            print(f"❌ Failed to calculate memory stats: {e}")
            return {}
    
    async def _calculate_goal_progress(self) -> Dict[str, float]:
        """Calculate goal progress"""
        try:
            db = await get_database()
            
            goals = []
            for doc in await db.personal_goals.find().to_list(length=None):
                goals.append(PersonalGoal(**doc))
            
            progress = {}
            for goal in goals:
                if goal.status == GoalStatus.COMPLETED:
                    progress[goal.id] = 1.0
                elif goal.status == GoalStatus.IN_PROGRESS:
                    # Calculate progress based on milestones
                    completed_milestones = len([m for m in goal.milestones if m.get("completed", False)])
                    total_milestones = len(goal.milestones)
                    if total_milestones > 0:
                        progress[goal.id] = completed_milestones / total_milestones
                    else:
                        progress[goal.id] = 0.3  # Default progress for in-progress goals
                else:
                    progress[goal.id] = 0.0
            
            return progress
        except Exception as e:
            print(f"❌ Failed to calculate goal progress: {e}")
            return {}
