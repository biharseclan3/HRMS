CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'User', -- 'Admin', 'User'
    name TEXT NOT NULL,
    designation TEXT,
    email TEXT,
    contact TEXT,
    building TEXT,
    joining_date TEXT,
    exit_date TEXT,
    shift_timing TEXT DEFAULT '09:00-18:00',
    status TEXT DEFAULT 'Active', -- 'Active', 'Resigned'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    punch_in_time TEXT,
    punch_in_image TEXT,
    punch_out_time TEXT,
    punch_out_image TEXT,
    duration REAL DEFAULT 0, -- In hours or minutes, let's say hours
    status TEXT, -- 'Present', 'Late', 'Half Day', 'Absent', 'Holiday'
    FOREIGN KEY (user_id) REFERENCES users (id),
    UNIQUE(user_id, date)
);

CREATE TABLE IF NOT EXISTS leave_balances (
    user_id INTEGER PRIMARY KEY,
    cl REAL DEFAULT 10, -- Casual Leave
    pl REAL DEFAULT 10, -- Privilege Leave
    sl REAL DEFAULT 10, -- Sick Leave
    paid REAL DEFAULT 10, -- Paid Leave
    comp_off REAL DEFAULT 10, -- Compensatory Off
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS leaves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    type TEXT NOT NULL, -- 'CL', 'PL', 'SL', 'Paid', 'Comp Off'
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    duration_type TEXT DEFAULT 'Full', -- 'Full', 'Half'
    days_count REAL DEFAULT 0,
    reason TEXT, -- Dropdown value
    status TEXT DEFAULT 'Pending', -- 'Pending', 'Approved', 'Rejected'
    admin_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS holidays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS allowed_ips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address TEXT UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    description TEXT,
    receipt_image TEXT,
    status TEXT DEFAULT 'Pending',
    admin_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
