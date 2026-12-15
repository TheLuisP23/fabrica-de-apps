-- Categorías propias de gasto e ingreso, e ingresos. La tabla gastos no cambia.

CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 50),
    clase TEXT NOT NULL CHECK (clase IN ('gasto', 'ingreso')),
    UNIQUE (clase, nombre)
);

CREATE TABLE IF NOT EXISTS ingresos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monto REAL NOT NULL CHECK (monto > 0),
    tipo TEXT NOT NULL CHECK (length(tipo) BETWEEN 1 AND 50)
);
