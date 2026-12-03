
db.event_content.insertMany([
  {
    eventId: 101,
    title: "Music Festival",
    description: "A live music festival featuring rock and alternative artists.",
    tags: ["Music", "Live Entertainment"],
    performers: ["The Midnight Band", "Electric Avenue"],
    genres: ["Rock", "Alternative"],
    ageRestriction: 18,
    reviews: [
      {
        userId: 1,
        rating: 5,
        comment: "Great music and atmosphere.",
        createdAt: ISODate("2026-11-15T14:30:00Z")
      }
    ]
  },
  {
    eventId: 102,
    title: "Technology Conference",
    description: "A conference covering artificial intelligence and data science.",
    tags: ["AI", "Data Science", "Technology"],
    speakers: [
      {
        name: "Maria Chen",
        organization: "TechAI",
        topics: ["Machine Learning", "Generative AI"]
      }
    ],
    schedule: [
      {
        time: "09:00",
        session: "Opening Keynote",
        room: "Conference Hall A"
      },
      {
        time: "11:00",
        session: "Machine Learning Applications",
        room: "Conference Hall B"
      }
    ],
    reviews: [
      {
        userId: 2,
        rating: 5,
        comment: "Very informative presentations.",
        createdAt: ISODate("2026-11-16T12:00:00Z")
      }
    ]
  },
  {
    eventId: 103,
    title: "Basketball Game",
    description: "A basketball game between two local teams.",
    tags: ["Sports", "Basketball"],
    sport: "Basketball",
    league: "Community League",
    teams: ["City Hawks", "Valley Tigers"],
    reviews: [
      {
        userId: 3,
        rating: 4,
        comment: "An exciting game.",
        createdAt: ISODate("2026-11-17T20:00:00Z")
      }
    ]
  },
  {
    eventId: 104,
    title: "University Career Fair",
    description: "A university career and networking event.",
    tags: ["University", "Career", "Networking"],
    department: "Career Services",
    participatingOrganizations: [
      "Tech Solutions",
      "Data Systems",
      "Engineering Group"
    ],
    schedule: [
      {
        time: "10:00",
        session: "Employer Networking"
      },
      {
        time: "13:00",
        session: "Career Development Panel"
      }
    ],
    reviews: []
  },
  {
    eventId: 105,
    title: "Python Workshop",
    description: "An introductory Python programming workshop.",
    tags: ["Programming", "Python", "Education"],
    instructor: {
      name: "Alex Morgan",
      specialization: "Software Development"
    },
    skillLevel: "Beginner",
    durationHours: 3,
    materials: ["Laptop", "Python", "VS Code"],
    reviews: []
  },
  {
    eventId: 106,
    title: "Community Gathering",
    description: "A community gathering featuring local organizations and activities.",
    tags: ["Community", "Social"],
    activities: [
      "Live Music",
      "Food Vendors",
      "Community Networking"
    ],
    familyFriendly: true,
    organizer: "Community Events Committee",
    reviews: []
  }
])
