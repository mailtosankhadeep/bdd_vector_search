#!/usr/bin/env python3
"""
Setup script for Qdrant database initialization.
Creates collections and validates the database setup.
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.qdrant_client import QdrantClient
from src.database.collections import CollectionManager
from src.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def setup_database() -> bool:
    """Set up Qdrant database with BDD collections.
    
    Returns:
        True if setup successful, False otherwise
    """
    logger.info("🚀 Starting Qdrant database setup...")
    
    # Initialize client
    client = QdrantClient()
    
    # Connect to Qdrant
    logger.info("📡 Connecting to Qdrant...")
    if not await client.connect():
        logger.error("❌ Failed to connect to Qdrant database")
        return False
    
    logger.info("✅ Connected to Qdrant successfully")
    
    try:
        # Initialize collection manager
        collection_manager = CollectionManager(client)
        
        # Setup collections
        logger.info("🏗️ Setting up BDD collections...")
        results = await collection_manager.setup_collections(recreate=False)
        
        # Report results
        success_count = sum(1 for success in results.values() if success)
        total_count = len(results)
        
        logger.info(f"📊 Collection setup: {success_count}/{total_count} successful")
        
        for collection_name, success in results.items():
            status = "✅" if success else "❌"
            logger.info(f"  {status} {collection_name}")
        
        # Validate collections
        logger.info("🔍 Validating collections...")
        validation_results = collection_manager.validate_collections()
        
        all_valid = True
        for collection_name, validation in validation_results.items():
            if validation['exists'] and validation.get('dimension_match', True):
                logger.info(f"  ✅ {collection_name}: {validation['message']}")
            else:
                logger.error(f"  ❌ {collection_name}: {validation['message']}")
                all_valid = False
        
        # Get summary
        summary = collection_manager.get_collections_summary()
        logger.info("📈 Database Summary:")
        logger.info(f"  Total collections: {summary['total_collections']}")
        logger.info(f"  Total scenarios: {summary['total_scenarios']}")
        logger.info(f"  Device distribution: {summary['device_distribution']}")
        
        # Health check
        logger.info("🏥 Performing health check...")
        health = client.health_check()
        
        if health['status'] == 'healthy':
            logger.info("✅ Database health check passed")
            logger.info(f"  Host: {health['host']}:{health['port']}")
            logger.info(f"  Collections: {len(health['collections'])}")
            logger.info(f"  Total points: {health['total_points']}")
        else:
            logger.error(f"❌ Database health check failed: {health['status']}")
            all_valid = False
        
        return all_valid and success_count == total_count
        
    except Exception as e:
        logger.error(f"❌ Database setup failed: {e}")
        return False
    
    finally:
        # Cleanup
        client.disconnect()


async def reset_database() -> bool:
    """Reset database by deleting and recreating all collections.
    
    Returns:
        True if reset successful, False otherwise
    """
    logger.info("🗑️ Resetting Qdrant database...")
    
    client = QdrantClient()
    
    if not await client.connect():
        logger.error("❌ Failed to connect to Qdrant database")
        return False
    
    try:
        collection_manager = CollectionManager(client)
        
        # Delete existing collections
        logger.info("🗑️ Deleting existing collections...")
        delete_results = collection_manager.cleanup_collections()
        
        # Recreate collections
        logger.info("🏗️ Recreating collections...")
        create_results = await collection_manager.setup_collections(recreate=True)
        
        success = all(delete_results.values()) and all(create_results.values())
        
        if success:
            logger.info("✅ Database reset completed successfully")
        else:
            logger.error("❌ Database reset failed")
        
        return success
        
    except Exception as e:
        logger.error(f"❌ Database reset failed: {e}")
        return False
    
    finally:
        client.disconnect()


async def check_database_status() -> Dict[str, Any]:
    """Check current database status without making changes.
    
    Returns:
        Dictionary with database status information
    """
    logger.info("🔍 Checking database status...")
    
    client = QdrantClient()
    
    if not await client.connect():
        return {
            'connected': False,
            'error': 'Failed to connect to Qdrant'
        }
    
    try:
        collection_manager = CollectionManager(client)
        
        # Get health check
        health = client.health_check()
        
        # Get validation results
        validation = collection_manager.validate_collections()
        
        # Get summary
        summary = collection_manager.get_collections_summary()
        
        status = {
            'connected': True,
            'health': health,
            'validation': validation,
            'summary': summary,
            'configuration': {
                'embedding_model': settings.EMBEDDING_MODEL,
                'embedding_dimension': settings.EMBEDDING_DIMENSION,
                'desktop_collection': settings.DESKTOP_COLLECTION,
                'mobile_collection': settings.MOBILE_COLLECTION,
            }
        }
        
        return status
        
    except Exception as e:
        return {
            'connected': True,
            'error': f'Status check failed: {e}'
        }
    
    finally:
        client.disconnect()


async def main():
    """Main function for database setup script."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Qdrant Database Setup')
    parser.add_argument(
        'action',
        choices=['setup', 'reset', 'status'],
        help='Action to perform'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        if args.action == 'setup':
            success = await setup_database()
            sys.exit(0 if success else 1)
        
        elif args.action == 'reset':
            # Confirm reset action
            response = input("⚠️  This will delete all existing data. Continue? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Reset cancelled")
                sys.exit(0)
            
            success = await reset_database()
            sys.exit(0 if success else 1)
        
        elif args.action == 'status':
            status = await check_database_status()
            
            if status.get('connected'):
                logger.info("✅ Database connection successful")
                
                if 'health' in status:
                    health = status['health']
                    logger.info(f"Health status: {health.get('status', 'unknown')}")
                    logger.info(f"Collections: {len(health.get('collections', []))}")
                    logger.info(f"Total points: {health.get('total_points', 0)}")
                
                if 'summary' in status:
                    summary = status['summary']
                    logger.info(f"Total scenarios: {summary.get('total_scenarios', 0)}")
                
            else:
                logger.error(f"❌ {status.get('error', 'Unknown error')}")
                sys.exit(1)
    
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(0)
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())