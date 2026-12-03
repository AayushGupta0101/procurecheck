from app import nexus
for m in nexus._client().models.list().data:
    print(m.id)