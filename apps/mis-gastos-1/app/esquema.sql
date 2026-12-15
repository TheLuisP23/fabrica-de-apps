-- Tablas de la aplicación. Usa siempre CREATE TABLE IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS gastos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monto REAL NOT NULL CHECK (monto > 0),
    tipo TEXT NOT NULL CHECK (length(tipo) BETWEEN 1 AND 50)
);
