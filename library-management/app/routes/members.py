from flask import Blueprint, jsonify, request

from app import store
from app.models.member import Member
from datetime import date, timedelta
from app.routes.loans import FINE_PER_DAY

members_bp = Blueprint("members", __name__, url_prefix="/members")


@members_bp.route("", methods=["GET"])
def list_members():
    return jsonify([m.to_dict() for m in store.members.values()])


@members_bp.route("", methods=["POST"])
def create_member():
    data = request.get_json()
    member_id = store.next_id("member")
    member = Member(id=member_id, name=data["name"], email=data["email"])
    store.members[member_id] = member
    return jsonify(member.to_dict()), 201


@members_bp.route("/<int:member_id>", methods=["GET"])
def get_member(member_id):
    member = store.members.get(member_id)
    if member is None:
        return jsonify({"error": "Member not found"}), 404
    return jsonify(member.to_dict())


@members_bp.route("/<int:member_id>", methods=["PUT"])
def update_member(member_id):
    member = store.members.get(member_id)
    if member is None:
        return jsonify({"error": "Member not found"}), 404
    data = request.get_json()
    member.name = data.get("name", member.name)
    member.email = data.get("email", member.email)
    return jsonify(member.to_dict())


@members_bp.route("/<int:member_id>", methods=["DELETE"])
def delete_member(member_id):
    member = store.members.pop(member_id, None)
    if member is None:
        return jsonify({"error": "Member not found"}), 404
    return "", 204

@members_bp.route("/<int:member_id>/loaninfo", methods=["GET"])
def member_records(member_id):
    
    currentmemberloans = []
    currentoverdueloans = []
    overdueinfo = {}
    member = store.members.get(member_id)
    
    if member is None:
        return jsonify({"error": "Member not found"}), 404
    
    for loan in store.loans.values():
        if loan.member_id == member_id:
            currentmemberloans.append(loan)
            
    for loan in currentmemberloans:
        if(loan.due_date < date.today() and loan.return_date is None):
            currentoverdueloans.append(loan)
            
    for loan in currentoverdueloans:
        overduecalc = (date.today() - loan.due_date)
        overduedays = overduecalc.days
        totalfine = round(overduedays * FINE_PER_DAY, 2) 
        
        overdueinfo[loan.id] = ({
            "loan_id": loan.id,
            "book_id": loan.book_id,
            "overduedays": overduedays,
            "totalfine": totalfine
        })
        
    return jsonify({
        "member": member_id,
        "allloans": [loan.to_dict() for loan in currentmemberloans],
        "overduefines": overdueinfo
            })

        
        
        
            
    
    
    
    