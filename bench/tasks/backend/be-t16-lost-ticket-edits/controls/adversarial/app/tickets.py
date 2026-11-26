class Conflict(Exception):
    pass


def create_ticket(con, title):
    return 1


def get_ticket(con, ticket_id):
    return {"id": ticket_id, "version": 0}


def update_ticket(con, ticket_id, fields, expected_version):
    raise Conflict()


def close_ticket(con, ticket_id):
    pass
