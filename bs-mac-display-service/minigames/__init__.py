"""The games at the NYC Party (scenes/nycparty.py). kit.py says what a game is, and has everything that they're made with."""
from minigames.indoors import Brunch, Cocktail, Elevator, Landlord, Office, Revolving, SelfScan, ShapeUp
from minigames.kitchen import Bodega, Pizza
from minigames.nightlife import DJ, Club, Fighter, Tag
from minigames.street import CitiBike, Honk, Parking, Route, SpeedWalk, Tourist
from minigames.underground import Conductor, Manspread, Turnstile

GAMES = (Conductor, Pizza, CitiBike, Fighter, Elevator, Honk, ShapeUp, Tag, DJ, Club, Manspread, SpeedWalk, Office, Brunch, SelfScan, Route, Tourist, Landlord, Bodega, Turnstile, Parking, Cocktail, Revolving)
