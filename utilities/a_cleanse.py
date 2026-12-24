# Clean all __pycache__
# Clean all migrations
# Remove db.sqlite3
import os.path
import glob
import MySQLdb

proj = "CRM"
apps = [
    "core",
]

root_dir = os.path.abspath(os.curdir)

print("Delete: __pycache__ of proj")
files = glob.glob(os.path.join(root_dir, proj, "__pycache__", "*"))
for f in files:
    os.remove(f)

# __pycache__
print("Delete: __pycache__ of apps")
for app in apps:
    files = glob.glob(os.path.join(root_dir, app, "__pycache__", "*"))
    for f in files:
        os.remove(f)

# migrations -> __pycache__
print("Delete app migrations")
for app in apps:
    tbd = os.path.join(root_dir, app, "migrations", "__pycache__", "*")
    print(tbd)
    files = glob.glob(tbd)
    for f in files:
        os.remove(f)

# migrations
print("Deleting migrations")
for app in apps:
    tbd = os.path.join(root_dir, app, "migrations", "*")
    print(tbd)
    files = glob.glob(tbd)
    for f in files:
        try:
            os.remove(f)
        except PermissionError:
            pass

# MySQL
try:
    connection = MySQLdb.connect(
        host="localhost", user="root", password="", database="crm"
    )
    cursor = connection.cursor()
    sql = "DROP SCHEMA `crm`"
    cursor.execute(sql)
except MySQLdb.Error as e:
    print(f"Error: {e}")
finally:
    if connection.open:
        cursor.close()
        connection.close()

try:
    connection = MySQLdb.connect(host="localhost", user="root", password="")
    cursor = connection.cursor()
    sql = "CREATE DATABASE `crm`"
    cursor.execute(sql)
except MySQLdb.Error as e:
    print(f"Error: {e}")
finally:
    if connection.open:
        cursor.close()
        connection.close()
