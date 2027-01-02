from django.db import migrations, models


def create_airline_table(apps, schema_editor):

    Airline = apps.get_model('flights', 'Airline')

    tables = schema_editor.connection.introspection.table_names()

    if Airline._meta.db_table not in tables:
        schema_editor.create_model(Airline)


class Migration(migrations.Migration):

    dependencies = [
        ('flights', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name='Airline',
                    fields=[
                        ('id', models.BigAutoField(
                            primary_key=True,
                            serialize=False,
                            auto_created=True,
                            verbose_name='ID'
                        )),
                        ('airline_name', models.CharField(
                            max_length=100
                        )),
                        ('airline_code', models.CharField(
                            max_length=3,
                            unique=True
                        )),
                        ('is_active', models.BooleanField(
                            default=True
                        )),
                        ('is_deleted', models.BooleanField(
                            default=False
                        )),
                        ('created_at', models.DateTimeField(
                            auto_now_add=True
                        )),
                        ('updated_at', models.DateTimeField(
                            auto_now=True
                        )),
                    ],
                ),
            ],
            database_operations=[],
        ),

        migrations.RunPython(
            create_airline_table
        ),
    ]