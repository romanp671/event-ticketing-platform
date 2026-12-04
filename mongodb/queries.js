use("event_ticketing");

// query 1: Find events containing a particular tag
db.event_content.find({ tags: "Python" });

// query 2: Find events featuring a particular speaker
db.event_content.find({ "speakers.name": "Maria Chen" });

// query 3: Find events with reviews above a specified rating
db.event_content.find({ "reviews.rating": { $gt: 4 } });

// query 4: Find events containing combinations of nested attributes
db.event_content.find({
  schedule: {
    $elemMatch: {
      time: "11:00",
      room: "Conference Hall B"
    }
  }
});

// query 5: Find concerts belonging to a particular genre
db.event_content.find({ genres: "Rock" });

// query 6: Find events matching multiple values with projection
db.event_content.find(
  { tags: { $in: ["Music", "Workshop", "Tech"] } },
  { _id: 0, eventId: 1, title: 1, tags: 1 }
);

// query 7: Append a new review to an event
db.event_content.updateOne(
  { eventId: 101 },
  {
    $push: {
      reviews: {
        reviewer: "Alex Rivera",
        rating: 5,
        comment: "Great sound and lineup."
      }
    }
  }
);

// query 8: Find events with a genres field and project title and genres
db.event_content.find(
  { genres: { $exists: true } },
  { _id: 0, title: 1, genres: 1 }
);

// query 9: Create an index on eventId for fast event content lookups
db.event_content.createIndex({ eventId: 1 })

// query 10: Delete a sample document with deleteOne()
db.event_content.deleteOne({ eventId: 999 });
