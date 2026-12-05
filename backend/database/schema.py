from backend.database.connection import get_db_connection


TABLES = {
    "call_records": """
CREATE TABLE IF NOT EXISTS `call_records` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `sanitized_transcript` longtext COLLATE utf8mb4_unicode_ci,
  `call_summary` text COLLATE utf8mb4_unicode_ci,
  `preferred_language` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'Unknown',
  `user_sentiment` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `call_successful` tinyint(1) DEFAULT NULL,
  `duration_seconds` int DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `call_id` (`call_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "users": """
CREATE TABLE IF NOT EXISTS `users` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` enum('Admin','Analyst') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Analyst',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `token_version` bigint NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "fraud_complaints": """
CREATE TABLE IF NOT EXISTS `fraud_complaints` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `complaint_reference_id` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fraud_category` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `classification_reason` text COLLATE utf8mb4_unicode_ci,
  `transaction_amount` decimal(15,2) DEFAULT NULL,
  `transaction_time` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `incident_description` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `bank_contacted` tinyint(1) DEFAULT NULL,
  `risk_level` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'Unknown',
  `risk_reason` text COLLATE utf8mb4_unicode_ci,
  `safety_guidance` text COLLATE utf8mb4_unicode_ci,
  `customer_confirmed` tinyint(1) NOT NULL DEFAULT '0',
  `status` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Registered',
  `is_simulated` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `complaint_reference_id` (`complaint_reference_id`),
  UNIQUE KEY `uq_complaint_call` (`call_id`),
  KEY `idx_fraud_category` (`fraud_category`),
  KEY `idx_risk_level` (`risk_level`),
  KEY `idx_complaint_status` (`status`),
  CONSTRAINT `fraud_complaints_ibfk_1` FOREIGN KEY (`call_id`) REFERENCES `call_records` (`call_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "escalation_requests": """
CREATE TABLE IF NOT EXISTS `escalation_requests` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `escalation_reason` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `risk_level` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'Unknown',
  `callback_requested` tinyint(1) DEFAULT '0',
  `status` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT 'Pending',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_escalation_call` (`call_id`),
  KEY `idx_escalation_status` (`status`),
  CONSTRAINT `escalation_requests_ibfk_1` FOREIGN KEY (`call_id`) REFERENCES `call_records` (`call_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "evaluation_results": """
CREATE TABLE IF NOT EXISTS `evaluation_results` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `context_retention_score` decimal(5,2) DEFAULT NULL,
  `fraud_identification_score` decimal(5,2) DEFAULT NULL,
  `safety_guidance_score` decimal(5,2) DEFAULT NULL,
  `response_relevance_score` decimal(5,2) DEFAULT NULL,
  `privacy_compliance_score` decimal(5,2) DEFAULT NULL,
  `hallucination_detected` tinyint(1) DEFAULT NULL,
  `overall_score` decimal(5,2) DEFAULT NULL,
  `evaluation_notes` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_evaluation_call` (`call_id`),
  CONSTRAINT `evaluation_results_ibfk_1` FOREIGN KEY (`call_id`) REFERENCES `call_records` (`call_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "webhook_events": """
CREATE TABLE IF NOT EXISTS `webhook_events` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `event_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `processing_status` enum('Pending','Processing','Completed','Failed') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Pending',
  `attempt_count` int NOT NULL DEFAULT '0',
  `received_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `processed_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_webhook_event` (`call_id`,`event_type`),
  KEY `idx_webhook_status` (`processing_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "investigation_results": """
CREATE TABLE IF NOT EXISTS `investigation_results` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fraud_category` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `transaction_amount` decimal(15,2) DEFAULT NULL,
  `incident_description` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `risk_level` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Unknown',
  `risk_reason` text COLLATE utf8mb4_unicode_ci,
  `safety_guidance` longtext COLLATE utf8mb4_unicode_ci,
  `human_escalation_required` tinyint(1) DEFAULT '0',
  `escalation_reason` text COLLATE utf8mb4_unicode_ci,
  `callback_requested` tinyint(1) DEFAULT '0',
  `final_response` longtext COLLATE utf8mb4_unicode_ci,
  `is_simulated` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `call_id` (`call_id`),
  KEY `idx_investigation_category` (`fraud_category`),
  KEY `idx_investigation_risk` (`risk_level`),
  CONSTRAINT `investigation_results_ibfk_1` FOREIGN KEY (`call_id`) REFERENCES `call_records` (`call_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    "investigation_jobs": """
CREATE TABLE IF NOT EXISTS `investigation_jobs` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `call_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` enum('Pending','Processing','Completed','Failed') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Pending',
  `attempt_count` int NOT NULL DEFAULT '0',
  `worker_token` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `last_error` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `started_at` timestamp NULL DEFAULT NULL,
  `completed_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `call_id` (`call_id`),
  KEY `idx_job_status` (`status`),
  CONSTRAINT `investigation_jobs_ibfk_1` FOREIGN KEY (`call_id`) REFERENCES `call_records` (`call_id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
}


def initialize_database():

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor()

        print("Initializing FraudShield database...\n")

        for table_name, query in TABLES.items():

            cursor.execute(query)

            print(f"Table ready: {table_name}")

        connection.commit()

        cursor.execute("SHOW TABLES")

        existing_tables = {
            row[0] for row in cursor.fetchall()
        }

        missing_tables = set(TABLES) - existing_tables

        if missing_tables:

            raise RuntimeError(
                f"Missing tables: {missing_tables}"
            )

        print("\nDatabase verification:")

        for table_name in sorted(TABLES):

            print(f"  [OK] {table_name}")

        print(f"\nRequired Tables: {len(TABLES)}")

        print(
            "\nFraudShield database schema "
            "initialized successfully!"
        )

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


if __name__ == "__main__":

    initialize_database()