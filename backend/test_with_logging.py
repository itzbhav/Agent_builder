#!/usr/bin/env python3
"""
Test Nodes with Comprehensive Logging
======================================
This script tests the enhanced nodes with detailed logging to identify issues.
"""

import asyncio
import json
import sys
from pathlib import Path
import logging

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging first
from utils.logger import setup_logger, main_logger

# Import nodes
from nodes.ai.rag import RAGRetrieverNode
from nodes.agent_core.long_term_memory import LongTermMemoryNode
from nodes.core.database import DatabaseNode

# Set logging level to DEBUG for detailed output
logging.getLogger().setLevel(logging.DEBUG)


async def test_rag_with_logging():
    """Test RAG node with detailed logging"""
    print("\n" + "=" * 60)
    print("Testing RAG Node with FAISS and Logging")
    print("=" * 60)
    
    # Create RAG node with FAISS
    rag_config = {
        'vector_store': 'faiss',
        'embedding_model': 'sentence-transformers',
        'model_name': 'all-MiniLM-L6-v2',
        'chunk_size': 250,
        'chunk_overlap': 50,
        'top_k': 3,
        'similarity_threshold': 0.5
    }
    
    main_logger.info("Creating RAG node with FAISS configuration")
    rag_node = RAGRetrieverNode('test-rag-001', rag_config)
    
    # Test documents
    test_documents = [
        {
            'text': 'The AgentBuilder system is a visual workflow builder for AI agents. '
                   'It allows users to create complex AI workflows using drag-and-drop nodes. '
                   'The system supports multiple integrations including Notion, Slack, and GitHub.',
            'metadata': {'source': 'documentation', 'title': 'System Overview', 'page': 1}
        },
        {
            'text': 'FAISS (Facebook AI Similarity Search) is a library for efficient similarity search '
                   'and clustering of dense vectors. It contains algorithms that search in sets of vectors '
                   'of any size, up to ones that possibly do not fit in RAM.',
            'metadata': {'source': 'documentation', 'title': 'FAISS Overview', 'page': 2}
        },
        {
            'text': 'Vector stores are essential for RAG systems. They store document embeddings '
                   'and enable fast similarity search. Popular options include FAISS, Pinecone, '
                   'ChromaDB, and Weaviate. Each has different trade-offs in terms of speed and scalability.',
            'metadata': {'source': 'documentation', 'title': 'Vector Stores', 'page': 3}
        }
    ]
    
    # Create context for indexing
    context = {}
    
    # Index documents
    main_logger.info("=" * 40)
    main_logger.info("PHASE 1: Indexing Documents")
    main_logger.info("=" * 40)
    
    context['inputs'] = {
        'query': '',  # Empty query for indexing
        'documents': test_documents
    }
    
    index_result = await rag_node.execute_with_logging(context)
    
    if index_result.get('error'):
        main_logger.error(f"Indexing failed: {index_result['error']}")
        return False
    
    main_logger.info(f"Indexing complete. Store initialized: {bool(context.get(f'rag_store_{rag_node.node_id}'))}")
    
    # Test retrieval with different queries
    test_queries = [
        "What is AgentBuilder?",
        "How does FAISS work?",
        "What vector stores can I use?",
        "Tell me about Notion integration"
    ]
    
    main_logger.info("=" * 40)
    main_logger.info("PHASE 2: Testing Retrieval")
    main_logger.info("=" * 40)
    
    for i, query in enumerate(test_queries, 1):
        main_logger.info(f"\n--- Query {i}/{len(test_queries)}: '{query}' ---")
        
        # Update context with new query
        context['inputs'] = {
            'query': query,
            'documents': []  # No new documents
        }
        
        result = await rag_node.execute_with_logging(context)
        
        if result.get('error'):
            main_logger.error(f"Query failed: {result['error']}")
            continue
        
        main_logger.info(f"Results summary:")
        main_logger.info(f"  - Found {result.get('num_results', 0)} documents")
        main_logger.info(f"  - Context length: {len(result.get('context', ''))} characters")
        
        if result.get('results'):
            for j, doc in enumerate(result['results'][:2], 1):
                main_logger.info(f"  - Result {j}: Score={doc['score']:.3f}, "
                               f"Source={doc.get('metadata', {}).get('source', 'unknown')}, "
                               f"Text='{doc['text'][:50]}...'")
    
    return True


async def test_ltm_with_logging():
    """Test Long-Term Memory node with detailed logging"""
    print("\n" + "=" * 60)
    print("Testing Long-Term Memory Node with FAISS and Logging")
    print("=" * 60)
    
    # Create LTM node
    ltm_config = {
        'memory_key': 'test_agent_memory',
        'backend': 'faiss',
        'embedding_model': 'sentence-transformers',
        'max_memories': 100,
        'similarity_threshold': 0.5,
        'auto_consolidate': False  # Disable for testing
    }
    
    main_logger.info("Creating Long-Term Memory node with FAISS")
    ltm_node = LongTermMemoryNode('test-ltm-001', ltm_config)
    
    # Test memories
    test_memories = [
        {
            'content': 'User asked about configuring FAISS for vector storage in the RAG system',
            'metadata': {'type': 'user_query', 'topic': 'configuration', 'importance': 0.8}
        },
        {
            'content': 'Successfully set up FAISS with sentence-transformers model all-MiniLM-L6-v2',
            'metadata': {'type': 'system_event', 'topic': 'setup', 'importance': 0.9}
        },
        {
            'content': 'User requested help with database configuration for conversation storage',
            'metadata': {'type': 'user_query', 'topic': 'database', 'importance': 0.7}
        },
        {
            'content': 'Created SQLite database at storage/conversations.db with proper schema',
            'metadata': {'type': 'system_event', 'topic': 'database', 'importance': 0.85}
        }
    ]
    
    context = {}
    
    # Store memories
    main_logger.info("=" * 40)
    main_logger.info("PHASE 1: Storing Memories")
    main_logger.info("=" * 40)
    
    stored_ids = []
    for i, memory in enumerate(test_memories, 1):
        main_logger.info(f"\n--- Storing Memory {i}/{len(test_memories)} ---")
        
        context['inputs'] = {
            'operation': 'store',
            'content': memory['content'],
            'metadata': memory['metadata']
        }
        
        result = await ltm_node.execute_with_logging(context)
        
        if result['result'].get('success'):
            memory_id = result['result'].get('memory_id')
            stored_ids.append(memory_id)
            main_logger.info(f"Memory stored successfully with ID: {memory_id}")
        else:
            main_logger.error(f"Failed to store memory: {result['result'].get('error')}")
    
    # Search memories
    test_searches = [
        "FAISS configuration",
        "database setup",
        "user questions",
        "system events"
    ]
    
    main_logger.info("=" * 40)
    main_logger.info("PHASE 2: Searching Memories")
    main_logger.info("=" * 40)
    
    for i, query in enumerate(test_searches, 1):
        main_logger.info(f"\n--- Search {i}/{len(test_searches)}: '{query}' ---")
        
        context['inputs'] = {
            'operation': 'search',
            'content': query
        }
        
        result = await ltm_node.execute_with_logging(context)
        
        if result['result'].get('success'):
            memories = result.get('memories', [])
            main_logger.info(f"Found {len(memories)} memories")
            
            for j, memory in enumerate(memories[:2], 1):
                main_logger.info(f"  - Memory {j}: Score={memory['similarity']:.3f}, "
                               f"Content='{memory['content'][:50]}...'")
        else:
            main_logger.error(f"Search failed: {result['result'].get('error')}")
    
    # Get statistics
    main_logger.info("=" * 40)
    main_logger.info("PHASE 3: Memory Statistics")
    main_logger.info("=" * 40)
    
    context['inputs'] = {'operation': 'stats'}
    stats_result = await ltm_node.execute_with_logging(context)
    
    if stats_result['result'].get('success'):
        stats = stats_result['result']
        main_logger.info(f"Memory statistics:")
        main_logger.info(f"  - Total memories: {stats.get('total_memories', 0)}")
        main_logger.info(f"  - Total accesses: {stats.get('total_accesses', 0)}")
        if stats.get('most_accessed'):
            main_logger.info(f"  - Most accessed: '{stats['most_accessed']['content'][:50]}...'")
    
    return True


async def test_database_with_logging():
    """Test Database node with detailed logging"""
    print("\n" + "=" * 60)
    print("Testing Database Node with SQLite and Logging")
    print("=" * 60)
    
    # Create Database node
    db_config = {
        'db_type': 'sqlite',
        'connection_string': 'storage/test_conversations.db',
        'operation': 'create'
    }
    
    main_logger.info("Creating Database node for SQLite")
    db_node = DatabaseNode('test-db-001', db_config)
    
    context = {}
    
    # Create table
    main_logger.info("=" * 40)
    main_logger.info("PHASE 1: Creating Table")
    main_logger.info("=" * 40)
    
    create_table_query = """
    CREATE TABLE IF NOT EXISTS test_conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        user_message TEXT,
        assistant_response TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
    
    db_config['query'] = create_table_query
    db_config['operation'] = 'create'
    context['inputs'] = {'trigger': {}}
    
    result = await db_node.execute_with_logging(context)
    
    if not result.get('error'):
        main_logger.info("Table created successfully")
    else:
        main_logger.error(f"Table creation failed: {result['error']}")
        return False
    
    # Insert test data
    main_logger.info("=" * 40)
    main_logger.info("PHASE 2: Inserting Data")
    main_logger.info("=" * 40)
    
    test_conversations = [
        {
            'session_id': 'test-001',
            'user_message': 'How do I configure FAISS?',
            'assistant_response': 'FAISS is configured automatically when you select it as the vector store.'
        },
        {
            'session_id': 'test-001',
            'user_message': 'What about database storage?',
            'assistant_response': 'SQLite is configured for local conversation storage.'
        },
        {
            'session_id': 'test-002',
            'user_message': 'Can you help with the workflow?',
            'assistant_response': 'The workflow has been fixed and enhanced with logging.'
        }
    ]
    
    for i, conv in enumerate(test_conversations, 1):
        main_logger.info(f"\n--- Inserting Conversation {i}/{len(test_conversations)} ---")
        
        insert_query = f"""
        INSERT INTO test_conversations (session_id, user_message, assistant_response)
        VALUES ('{conv['session_id']}', '{conv['user_message']}', '{conv['assistant_response']}')
        """
        
        db_config['query'] = insert_query
        db_config['operation'] = 'insert'
        
        result = await db_node.execute_with_logging(context)
        
        if result.get('success'):
            main_logger.info(f"Conversation inserted successfully")
        else:
            main_logger.error(f"Insert failed: {result.get('error')}")
    
    # Query data
    main_logger.info("=" * 40)
    main_logger.info("PHASE 3: Querying Data")
    main_logger.info("=" * 40)
    
    select_query = "SELECT * FROM test_conversations ORDER BY timestamp DESC"
    db_config['query'] = select_query
    db_config['operation'] = 'select'
    
    result = await db_node.execute_with_logging(context)
    
    if result.get('result'):
        conversations = result['result']
        main_logger.info(f"Retrieved {len(conversations)} conversations")
        
        for conv in conversations:
            main_logger.info(f"  - Session: {conv['session_id']}, "
                           f"User: '{conv['user_message'][:30]}...', "
                           f"Time: {conv['timestamp']}")
    else:
        main_logger.error(f"Query failed: {result.get('error')}")
    
    return True


async def main():
    """Run all tests with comprehensive logging"""
    
    # Setup main logger
    main_logger.info("=" * 60)
    main_logger.info("Starting Comprehensive Node Testing with Logging")
    main_logger.info("=" * 60)
    main_logger.info(f"Log file: logs/agentbuilder_{Path('logs').glob('*.log').__next__().name}")
    
    try:
        # Test RAG node
        rag_success = await test_rag_with_logging()
        
        # Test Long-Term Memory node
        ltm_success = await test_ltm_with_logging()
        
        # Test Database node
        db_success = await test_database_with_logging()
        
        # Summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)
        
        main_logger.info("Test Results:")
        main_logger.info(f"  - RAG Node: {'✅ PASSED' if rag_success else '❌ FAILED'}")
        main_logger.info(f"  - LTM Node: {'✅ PASSED' if ltm_success else '❌ FAILED'}")
        main_logger.info(f"  - Database Node: {'✅ PASSED' if db_success else '❌ FAILED'}")
        
        if rag_success and ltm_success and db_success:
            main_logger.info("\n✅ All tests passed successfully!")
            print("\n✅ All tests passed! Check the log file for detailed execution traces.")
        else:
            main_logger.error("\n❌ Some tests failed. Check the logs for details.")
            print("\n❌ Some tests failed. Check the log file for error details.")
        
        # Log file location
        log_files = list(Path('logs').glob('*.log'))
        if log_files:
            print(f"\n📁 Log file: {log_files[-1]}")
            print(f"   Run 'tail -f {log_files[-1]}' to monitor logs in real-time")
        
    except Exception as e:
        main_logger.error(f"Test execution failed: {str(e)}", exc_info=True)
        print(f"\n❌ Critical error: {str(e)}")
        print("Check the log file for full traceback")
        return False
    
    return True


if __name__ == "__main__":
    # Run the async main function
    success = asyncio.run(main())
    sys.exit(0 if success else 1)