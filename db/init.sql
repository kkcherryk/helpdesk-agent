-- Fictional sample data. No real people.
CREATE TABLE employees (
  id          TEXT PRIMARY KEY CHECK (id ~ '^E[0-9]{3}$'),
  name        TEXT NOT NULL,
  department  TEXT NOT NULL,
  job_title   TEXT NOT NULL,
  manager_id  TEXT REFERENCES employees(id),
  joined_on   DATE NOT NULL,
  email       TEXT NOT NULL,
  phone       TEXT NOT NULL
);
CREATE TABLE leave_balances (
  employee_id TEXT REFERENCES employees(id),
  leave_type  TEXT CHECK (leave_type IN ('annual', 'sick')),
  total_days  INT NOT NULL,
  used_days   INT NOT NULL CHECK (used_days >= 0),
  PRIMARY KEY (employee_id, leave_type)
);
CREATE TABLE devices (
  asset_tag   TEXT PRIMARY KEY,
  employee_id TEXT REFERENCES employees(id),
  model       TEXT NOT NULL,
  issued_on   DATE NOT NULL
);
CREATE TABLE tickets (
  id          SERIAL PRIMARY KEY,
  employee_id TEXT NOT NULL REFERENCES employees(id),
  category    TEXT NOT NULL CHECK (category IN ('HR', 'IT')),
  priority    TEXT NOT NULL CHECK (priority IN ('normal', 'urgent')),
  summary     TEXT NOT NULL CHECK (length(summary) BETWEEN 5 AND 300),
  status      TEXT NOT NULL DEFAULT 'open',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO employees VALUES
 ('E100','Meera Nair','Engineering','Engineering Manager',NULL,'2019-04-01','meera.nair@northwind.example','+91 90000 00100'),
 ('E101','Arjun Rao','Engineering','Backend Engineer','E100','2022-07-11','arjun.rao@northwind.example','+91 90000 00101'),
 ('E102','Sara Khan','Engineering','Data Engineer','E100','2023-01-16','sara.khan@northwind.example','+91 90000 00102'),
 ('E103','Dev Patel','Finance','Accountant','E104','2021-09-06','dev.patel@northwind.example','+91 90000 00103'),
 ('E104','Lena Thomas','Finance','Finance Lead','E100','2020-02-03','lena.thomas@northwind.example','+91 90000 00104');
INSERT INTO leave_balances VALUES
 ('E100','annual',24,6),('E100','sick',12,1),('E101','annual',24,15),('E101','sick',12,4),
 ('E102','annual',24,9),('E102','sick',12,2),('E103','annual',24,24),('E103','sick',12,0),
 ('E104','annual',24,11),('E104','sick',12,3);
INSERT INTO devices VALUES
 ('NW-2201','E101','ThinkPad T14','2022-07-11'),('NW-2315','E102','MacBook Pro 14','2023-01-16'),
 ('NW-2109','E103','Dell Latitude 5420','2021-09-06');
INSERT INTO tickets (employee_id,category,priority,summary) VALUES
 ('E101','IT','normal','External monitor is not detected');

-- The MCP server signs in with this role: it can read, and add tickets. Nothing else.
CREATE ROLE helpdesk LOGIN PASSWORD 'helpdesk';
GRANT SELECT ON employees, leave_balances, devices, tickets TO helpdesk;
GRANT INSERT ON tickets TO helpdesk;
GRANT USAGE ON SEQUENCE tickets_id_seq TO helpdesk;
