from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///plans.db"

db = SQLAlchemy(app)

# Database Models   
class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    plan_name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    budget = db.Column(db.String(50), nullable=False)

class Option(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey("plan.id"), nullable=False)

class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    voter_name = db.Column(db.String(100), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey("option.id"), nullable=False)

@app.route("/")
def home():
    plans = Plan.query.all()
    return render_template("index.html", plans=plans)

# Create a new plan
@app.route("/create", methods=["GET", "POST"])
def create_plan():
    if request.method == "POST":
        plan_name = request.form["plan_name"]
        date = request.form["date"]
        budget = request.form["budget"]

        new_plan = Plan(
            plan_name=plan_name,
            date=date,
            budget=budget
        )

        db.session.add(new_plan)
        db.session.commit()

        return redirect(url_for("view_plan", plan_id=new_plan.id))

    return render_template("create_plan.html")

# View a plan, add options, and vote for options
@app.route("/plan/<int:plan_id>", methods=["GET", "POST"])
def view_plan(plan_id):
    plan = Plan.query.get_or_404(plan_id)

    if request.method == "POST":
        if "option_name" in request.form:
            option_name = request.form["option_name"]

            new_option = Option(
                name=option_name,
                plan_id=plan.id
            )

            db.session.add(new_option)
            db.session.commit()

        elif "voter_name" in request.form:
            voter_name = request.form["voter_name"]
            option_ids = request.form.getlist("option_ids")

            for option_id in option_ids:
                new_vote = Vote(
                    voter_name=voter_name,
                    option_id=option_id
                )

                db.session.add(new_vote)

            db.session.commit()

        return redirect(url_for("view_plan", plan_id=plan.id))

    options = Option.query.filter_by(plan_id=plan.id).all()

    return render_template("plan.html", plan=plan, options=options)

# Edit an existing plan 
@app.route("/plan/<int:plan_id>/edit", methods=["GET", "POST"])
def edit_plan(plan_id):
    plan = Plan.query.get_or_404(plan_id)

    if request.method == "POST":
        plan.plan_name = request.form["plan_name"]
        plan.date = request.form["date"]
        plan.budget = request.form["budget"]

        db.session.commit()

        return redirect(url_for("view_plan", plan_id=plan.id))

    return render_template("edit_plan.html", plan=plan)

# Display voting results for a plan
@app.route("/plan/<int:plan_id>/results")
def results(plan_id):
    plan = Plan.query.get_or_404(plan_id)
    options = Option.query.filter_by(plan_id=plan.id).all()

    results = []

    for option in options:
        vote_count = Vote.query.filter_by(option_id=option.id).count()

        results.append({
            "name": option.name,
            "votes": vote_count
        })

    results.sort(key=lambda result: result["votes"], reverse=True)

    total_votes = sum(result["votes"] for result in results)

    return render_template(
        "results.html",
        plan=plan,
        results=results,
        total_votes=total_votes
    )

@app.route("/plan/<int:plan_id>/delete", methods=["POST"])
def delete_plan(plan_id):
    plan = Plan.query.get_or_404(plan_id)

    options = Option.query.filter_by(plan_id=plan.id).all()

    for option in options:
        Vote.query.filter_by(option_id=option.id).delete()
        db.session.delete(option)

    db.session.delete(plan)
    db.session.commit()

    return redirect(url_for("home"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)