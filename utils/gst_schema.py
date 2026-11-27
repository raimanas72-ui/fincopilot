
"""GST invoice storage for preparation and review."""
from database import connection


def ensure_gst_schema():
    with connection() as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS gst_business_profiles (
            business_id TEXT PRIMARY KEY,
            gstin TEXT NOT NULL UNIQUE,
            legal_name TEXT NOT NULL,
            state_code TEXT NOT NULL,
            registration_type TEXT NOT NULL,
            filing_frequency TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS gst_documents (
            id INTEGER PRIMARY KEY,
            business_id TEXT NOT NULL,
            direction TEXT NOT NULL
                CHECK(direction IN ('sale', 'purchase')),
            document_type TEXT NOT NULL
                CHECK(document_type IN
                    ('invoice', 'credit_note', 'debit_note')),
            supplier_gstin TEXT NOT NULL,
            recipient_gstin TEXT,
            party_name TEXT NOT NULL,
            document_number TEXT NOT NULL,
            document_date TEXT NOT NULL,
            original_document_number TEXT,
            original_document_date TEXT,
            place_of_supply TEXT NOT NULL,
            reverse_charge INTEGER NOT NULL
                CHECK(reverse_charge IN (0, 1)),
            invoice_total_paise INTEGER NOT NULL
                CHECK(invoice_total_paise >= 0),
            source_name TEXT NOT NULL,
            source_row INTEGER,
            review_status TEXT NOT NULL DEFAULT 'draft'
                CHECK(review_status IN
                    ('draft', 'needs_review', 'reviewed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(business_id)
                REFERENCES gst_business_profiles(business_id)
        );

        CREATE TABLE IF NOT EXISTS gst_document_lines (
            id INTEGER PRIMARY KEY,
            document_id INTEGER NOT NULL,
            line_number INTEGER NOT NULL,
            description TEXT NOT NULL,
            hsn_sac TEXT,
            taxable_value_paise INTEGER NOT NULL
                CHECK(taxable_value_paise >= 0),
            gst_rate_basis_points INTEGER
                CHECK(gst_rate_basis_points >= 0),
            cgst_paise INTEGER NOT NULL CHECK(cgst_paise >= 0),
            sgst_utgst_paise INTEGER NOT NULL
                CHECK(sgst_utgst_paise >= 0),
            igst_paise INTEGER NOT NULL CHECK(igst_paise >= 0),
            cess_paise INTEGER NOT NULL CHECK(cess_paise >= 0),
            itc_review_status TEXT NOT NULL DEFAULT 'unreviewed'
                CHECK(itc_review_status IN
                    ('unreviewed', 'eligible', 'ineligible', 'needs_review')),
            itc_review_reason TEXT,
            FOREIGN KEY(document_id) REFERENCES gst_documents(id),
            UNIQUE(document_id, line_number)
        );

        CREATE INDEX IF NOT EXISTS idx_gst_documents_period
            ON gst_documents(business_id, document_date, direction);

        CREATE INDEX IF NOT EXISTS idx_gst_documents_reference
            ON gst_documents(
                business_id, supplier_gstin,
                document_number, document_date
            );
        """)
