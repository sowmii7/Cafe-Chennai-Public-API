from flask import Flask, jsonify, render_template, request, flash, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean
from rapidfuzz import fuzz
import os
import re
from dotenv import load_dotenv
import hmac


class Base(DeclarativeBase):
    pass

app = Flask(__name__)


load_dotenv()
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get("DBI_URI", 'sqlite:///cafe.db')
app.config["SECRET_KEY"] = os.environ.get('SECRET_KEY')
app.config["API_SECRET_KEY"] = os.environ.get('API_SECRET_KEY')

db = SQLAlchemy(model_class= Base)

db.init_app(app)

def normalize(text):
    return re.sub(r'[^a-z0-9]', '', text.lower())


class Cafes(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    name : Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(String(500), nullable=False)
    img_url: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet: Mapped[int] = mapped_column(Integer, nullable=False)
    has_wifi: Mapped[int] = mapped_column(Integer, nullable=False)
    has_sockets: Mapped[int] = mapped_column(Integer, nullable=False)
    can_take_calls: Mapped[int] = mapped_column(Integer, nullable=False)
    coffee_price: Mapped[str] = mapped_column(String(250), nullable=True)



    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "map_url": self.map_url,
            "img_url": self.img_url,
            "seats": self.seats,
            "coffee_price": self.coffee_price,
            "has_sockets": self.has_sockets,
            "has_toilet": self.has_toilet,
            "has_wifi": self.has_wifi,
            "can_take_calls": self.can_take_calls,
        }


with app.app_context():
    db.create_all()




@app.route('/')
def home():
    cafes = db.session.execute(db.select(Cafes)).scalars().all()
    return render_template('index.html', cafes=cafes)




@app.route('/search')
def search():
    query = request.args.get('q', '').strip().lower()

    # Empty search: go back to the full list
    if not query:
        return redirect(url_for('home'))

    results = []
    for cafe in Cafes.query.all():
        text = f"{cafe.name} {cafe.location}".lower()

        if query in text:
            score = 100                                # half word / exact part
        elif len(query) >= 3:
            score = fuzz.partial_ratio(query, text)    # typos
        else:
            score = 0                                  # too short to guess

        if score >= 75:
            results.append((score, cafe))

    # Best matches first
    results.sort(key=lambda item: item[0], reverse=True)
    cafes = [cafe for score, cafe in results]

    return render_template('index.html', cafes=cafes, searched = True)

@app.route('/add_new_cafe', methods=['POST', 'GET'])
def add_new_cafe():
    if request.method == 'POST':
        new_cafe = Cafes(
            name=request.form['cafe-name'].strip(),
            map_url=request.form['map_url'].strip(),
            img_url=request.form['img_url'].strip(),
            location=request.form['location'].strip(),
            seats=request.form['seats'],
            has_toilet = request.form['has_toilet'],
            has_wifi = request.form['has_wifi'],
            has_sockets = request.form['has_sockets'],
            can_take_calls = request.form['can_take_calls'],
            coffee_price = request.form['coffee_price'].strip()

        )
        db.session.add(new_cafe)
        db.session.commit()
        flash("You have successfully added a new cafe!")

    return render_template('add_newcafe.html')

@app.route('/update_price/<int:cafe_id>', methods=['POST', 'GET'])
def update_price(cafe_id):
    new_cafe_price = request.form.get('new_price','').strip()
    cafe = db.session.get(Cafes, cafe_id)

    if request.method == 'POST':
        cafe.coffee_price = new_cafe_price
        db.session.commit()
        flash("You have successfully updated your coffee price!", "Updated")
        return render_template('success.html')

    return render_template('update_price.html', cafe = cafe)

@app.route('/delete_cafe/<int:cafe_id>', methods=['POST', 'GET'])
def delete_cafe(cafe_id):

    cafe = db.session.get(Cafes, cafe_id)

    if request.method == 'POST':
        api_key = request.form.get('api_key')
        if api_key == os.environ.get("SECRET_KEY"):
            db.session.delete(cafe)
            db.session.commit()
        flash("You have successfully deleted your coffee price!", "Deleted")
        return render_template('success.html')

    return render_template('delete.html')

# -------------------------------------API DOCUMENTATION -----------------------------------------------------


@app.route('/get_cafe/<cafe_name>')
def get_cafe(cafe_name):

    search = normalize(cafe_name)

    matches = [
        cafe.to_dict()
        for cafe in Cafes.query.all()
        if search and search in normalize(cafe.name)
    ]

    if matches:
        return jsonify(cafes=matches)

    return jsonify(error={"Not Found": "Sorry, no cafe with that name was found."}), 404


@app.route('/get_all_cafes')
def get_all_cafes():
    cafes = db.session.execute(db.select(Cafes)).scalars().all()
    return jsonify(cafes = [cafe.to_dict() for cafe in cafes])

@app.route("/search_by_location")
def get_cafe_at_location():
    query_location = normalize(request.args.get("loc",""))

    if not query_location:
        return jsonify(error={"Bad Request": "Please provide a location, e.g. ?loc=Mylapore"}), 400

    matches = [
        cafe.to_dict()
        for cafe in Cafes.query.all()
        if query_location in normalize(cafe.location)
    ]

    if matches:
        return jsonify(cafes=matches)
    return jsonify(error={"Not Found": "Sorry, we don't have a cafe at that location."}), 404

@app.route("/update-price/<int:cafe_id>", methods=["PATCH"])
def patch_new_price(cafe_id):
    new_price = request.args.get("new_price")
    cafe = db.session.get(entity=Cafes, ident=cafe_id)
    if cafe:
        cafe.coffee_price = new_price
        db.session.commit()
        return jsonify(response={"success": "Successfully updated the price."}), 200
    else:
        return jsonify(error={"Not Found": "Sorry a cafe with that id was not found in the database."}), 404

@app.route("/report-closed/<int:cafe_id>", methods=["DELETE"])
def delete_cafe_server(cafe_id):
    api_key = request.args.get("api-key", '')
    expected_key = os.environ.get("API_SECRET_KEY", "")

    # Reject if the server has no key set, or the key doesn't match
    if not expected_key or not hmac.compare_digest(api_key, expected_key):
        return jsonify(error={"Forbidden": "Sorry, that's not allowed. Make sure you have the correct api-key."}), 403

    cafe = db.session.get(Cafes, cafe_id)
    if not cafe:
        return jsonify(error={"Not Found": "Sorry, a cafe with that id was not found in the database."}), 404

    db.session.delete(cafe)
    db.session.commit()
    return jsonify(response={"success": "Successfully deleted the cafe from the database."}), 200


if __name__ == "__main__":
    app.run(debug=True)

