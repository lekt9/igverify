#!/usr/bin/env python3
"""
Test script to manually verify Instagram accounts
This simulates what would happen if we had a valid Instagram session
"""

import sqlite3
from datetime import datetime

def mark_account_verified(username, verification_id):
    """Mark an Instagram account as verified in the database"""
    
    # Connect to the Instagram verification database
    verification_db = sqlite3.connect('verifications.db')
    verification_db.row_factory = sqlite3.Row
    
    # Update verification status
    cursor = verification_db.cursor()
    cursor.execute('''
        UPDATE verifications 
        SET status = 'verified', verified_at = ?
        WHERE id = ?
    ''', (datetime.now(), verification_id))
    
    # Add to verified accounts
    cursor.execute('''
        INSERT OR REPLACE INTO verified_accounts (username, verification_id, verified_at, last_checked, trust_score)
        VALUES (?, ?, ?, ?, ?)
    ''', (username, verification_id, datetime.now(), datetime.now(), 100))
    
    verification_db.commit()
    verification_db.close()
    
    # Connect to the app database
    app_db = sqlite3.connect('app_verification/app_users.db')
    app_db.row_factory = sqlite3.Row
    
    # Update app database
    cursor = app_db.cursor()
    cursor.execute('''
        UPDATE instagram_links 
        SET verification_status = 'verified', verified_at = ?, trust_score = 100
        WHERE verification_id = ?
    ''', (datetime.now(), verification_id))
    
    app_db.commit()
    app_db.close()
    
    print(f"✅ Successfully verified {username} with verification_id: {verification_id}")

def list_pending_verifications():
    """List all pending verifications"""
    try:
        # Check app database first
        app_db = sqlite3.connect('app_verification/app_users.db')
        app_db.row_factory = sqlite3.Row
        
        cursor = app_db.cursor()
        cursor.execute('''
            SELECT u.username as app_user, il.instagram_username, il.verification_id, il.verification_status
            FROM instagram_links il
            JOIN users u ON il.user_id = u.id
            WHERE il.verification_status = 'pending'
            ORDER BY il.created_at DESC
        ''')
        
        pending = cursor.fetchall()
        app_db.close()
        
        if not pending:
            print("No pending verifications found.")
            return []
        
        print("\n📋 Pending Verifications:")
        print("-" * 60)
        for row in pending:
            print(f"App User: {row['app_user']}")
            print(f"Instagram: @{row['instagram_username']}")
            print(f"Verification ID: {row['verification_id']}")
            print(f"Status: {row['verification_status']}")
            print("-" * 60)
        
        return pending
        
    except sqlite3.OperationalError as e:
        print(f"❌ Database error: {e}")
        return []

if __name__ == "__main__":
    print("🔍 Instagram Verification Test Tool")
    print("=" * 50)
    
    # List pending verifications
    pending = list_pending_verifications()
    
    if pending:
        print(f"\n Found {len(pending)} pending verification(s)")
        
        # Ask user which one to verify
        if len(pending) == 1:
            verification = pending[0]
            confirm = input(f"\nVerify @{verification['instagram_username']} for {verification['app_user']}? (y/n): ")
            if confirm.lower() == 'y':
                mark_account_verified(verification['instagram_username'], verification['verification_id'])
        else:
            print("\nEnter the number of the verification to complete:")
            for i, v in enumerate(pending):
                print(f"{i+1}. @{v['instagram_username']} (User: {v['app_user']})")
            
            try:
                choice = int(input("\nChoice: ")) - 1
                if 0 <= choice < len(pending):
                    verification = pending[choice]
                    mark_account_verified(verification['instagram_username'], verification['verification_id'])
                else:
                    print("❌ Invalid choice")
            except ValueError:
                print("❌ Please enter a valid number")