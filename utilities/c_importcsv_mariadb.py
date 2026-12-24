import csv
import MySQLdb
import os


# region core


def Topic(connection, cursor):
    file_name = "Topic.csv"
    csv_file = os.path.join(root_dir, "utilities", "source_files", "Core", file_name)
    rows = []
    with open(csv_file, "r", newline="", encoding="utf-8") as file:
        contents = csv.reader(file)
        next(contents)  # Skip the header row

        for row in contents:
            row = [None if x == "" else x for x in row]
            rows.append(row)

        insert_records = """
        INSERT INTO core_topic (
            TopicTitle,
            TopicDescription,
            IsActive,
            CreatedTs,
            ModifiedTs
        ) VALUES(
        %s,%s,%s,%s,%s
        )"""
        cursor.executemany(insert_records, rows)
        connection.commit()
    return "Imported - " + file_name


# endregion core


if __name__ == "__main__":
    root_dir = os.path.abspath(os.curdir)

    try:
        connection = MySQLdb.connect(
            host="localhost", user="root", password="root", database="crm"
        )
        cursor = connection.cursor()

        # core
        print(Topic(connection, cursor))

    except MySQLdb.Error as e:
        print(f"Error: {e}")

    finally:
        if connection.open:
            cursor.close()
            connection.close()

    print("Finished")
