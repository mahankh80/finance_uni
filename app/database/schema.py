"""SQLite schema definitions."""

SCHEMA_VERSION: int = 4

_SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_version (
        version INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        category_type TEXT NOT NULL CHECK (category_type IN ('income', 'expense')),
        color TEXT NOT NULL DEFAULT '#64748B',
        icon TEXT NOT NULL DEFAULT 'folder',
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER,
        amount REAL NOT NULL CHECK (amount > 0),
        transaction_type TEXT NOT NULL CHECK (
            transaction_type IN ('income', 'expense', 'transfer')
        ),
        description TEXT NOT NULL,
        transaction_date TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
        year INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
        budget_limit REAL NOT NULL CHECK (budget_limit > 0),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
        UNIQUE (category_id, month, year)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        theme TEXT NOT NULL DEFAULT 'light',
        currency TEXT NOT NULL DEFAULT 'Toman',
        date_format TEXT NOT NULL DEFAULT '%Y-%m-%d',
        language TEXT NOT NULL DEFAULT 'en',
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);",
    "CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);",
    "CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(transaction_type);",
    "CREATE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category_id);",
    "CREATE INDEX IF NOT EXISTS idx_categories_type ON categories(category_type);",
)


def get_migration_v2_statements() -> tuple[str, ...]:
    """Return SQL statements for v2 migration (remove legacy account_id)."""
    return (
        """
        CREATE TABLE IF NOT EXISTS transactions_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER,
            amount REAL NOT NULL CHECK (amount > 0),
            transaction_type TEXT NOT NULL CHECK (
                transaction_type IN ('income', 'expense', 'transfer')
            ),
            description TEXT NOT NULL,
            transaction_date TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        );
        """,
        """
        INSERT INTO transactions_new (
            id, category_id, amount, transaction_type,
            description, transaction_date, notes, created_at, updated_at
        )
        SELECT
            id, category_id, amount, transaction_type,
            description, transaction_date, notes, created_at, updated_at
        FROM transactions;
        """,
        "DROP TABLE transactions;",
        "ALTER TABLE transactions_new RENAME TO transactions;",
        "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);",
        "CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);",
        "CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(transaction_type);",
    )


def get_migration_v3_statements() -> tuple[str, ...]:
    """Return SQL statements for v3 migration (normalize default currency)."""
    return (
        "UPDATE settings SET currency = 'Toman' WHERE id = 1 AND currency = 'USD';",
    )


def get_migration_v4_statements() -> tuple[str, ...]:
    """Return SQL statements for v4 migration (monthly budget model)."""
    return (
        """
        CREATE TABLE IF NOT EXISTS budgets_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
            year INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
            budget_limit REAL NOT NULL CHECK (budget_limit > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            UNIQUE (category_id, month, year)
        );
        """,
        """
        INSERT OR IGNORE INTO budgets_new (
            category_id, month, year, budget_limit, created_at, updated_at
        )
        SELECT
            category_id,
            CAST(strftime('%m', start_date) AS INTEGER),
            CAST(strftime('%Y', start_date) AS INTEGER),
            amount,
            created_at,
            updated_at
        FROM budgets;
        """,
        "DROP TABLE budgets;",
        "ALTER TABLE budgets_new RENAME TO budgets;",
        "CREATE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category_id);",
        "CREATE INDEX IF NOT EXISTS idx_budgets_period ON budgets(year, month);",
    )


def get_schema_statements() -> tuple[str, ...]:
    """Return ordered SQL statements for schema initialization."""
    return _SCHEMA_STATEMENTS
