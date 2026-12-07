from flask import Blueprint, abort, current_app, jsonify, request

api_bp = Blueprint("api", __name__)


@api_bp.route("/api/events")
def api_events():
    """List approved events
    ---
    tags:
      - Events
    parameters:
      - name: q
        in: query
        type: string
        required: false
        description: Search by title
    responses:
      200:
        description: A list of approved events
    """
    service = current_app.extensions["event_service"]
    events = service.list_public(title=request.args.get("q") or None)
    return jsonify(events)


@api_bp.route("/api/events/<int:event_id>")
def api_event(event_id):
    """Get one approved event
    ---
    tags:
      - Events
    parameters:
      - name: event_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: The event
      404:
        description: Event not found
    """
    event = current_app.extensions["event_service"].get_event(event_id)
    if event is None or event["status"] != "approved":
        abort(404)
    return jsonify(event)
