import itertools
import random

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apis.models import Api, Endpoint
from testing.models import CampagneTest
from users.models import CustomUser


class Command(BaseCommand):
    help = 'Generate varied pending load test campaigns for a specific user without starting Locust.'

    def add_arguments(self, parser):
        parser.add_argument('--user-id', type=int, required=True, help='ID of the user who will own the generated campaigns.')
        parser.add_argument('--count', type=int, required=True, help='Number of campaigns to generate.')
        parser.add_argument('--seed', type=int, default=None, help='Optional random seed for reproducible generation.')

    def handle(self, *args, **options):
        user_id = options['user_id']
        count = options['count']
        seed = options['seed']

        if count <= 0:
            raise CommandError('The --count value must be greater than 0.')

        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist as exc:
            raise CommandError(f'No user found with id {user_id}.') from exc

        apis = list(Api.objects.filter(user=user))
        if not apis:
            raise CommandError(f'User {user_id} has no APIs available for campaign generation.')

        endpoints = list(Endpoint.objects.filter(api__user=user).select_related('api'))
        if not endpoints:
            raise CommandError(f'User {user_id} has no endpoints available for campaign generation.')

        for endpoint in endpoints:
            if endpoint.api is None or endpoint.api.user_id != user.id:
                raise CommandError('Found an endpoint that does not belong to the selected user.')

        existing_configs = set(
            CampagneTest.objects.filter(user=user).values_list(
                'api_id', 'endpoint_id', 'test_type', 'number_of_users', 'spawn_rate', 'duration'
            )
        )

        number_of_users_values = [2, 5, 10, 20, 50, 100, 200]
        spawn_rate_values = [1, 2, 5, 10, 20]
        duration_values = [15, 30, 60, 120]
        test_type_values = ['LOAD', 'STRESS']

        candidate_configs = []
        for endpoint in endpoints:
            api = endpoint.api
            if api is None or api.user_id != user.id:
                continue
            if api.id != endpoint.api_id:
                continue

            for test_type, number_of_users, spawn_rate, duration in itertools.product(
                test_type_values,
                number_of_users_values,
                spawn_rate_values,
                duration_values,
            ):
                if spawn_rate > number_of_users:
                    continue

                config_key = (api.id, endpoint.id, test_type, number_of_users, spawn_rate, duration)
                if config_key in existing_configs:
                    continue

                candidate_configs.append(
                    {
                        'api': api,
                        'endpoint': endpoint,
                        'test_type': test_type,
                        'number_of_users': number_of_users,
                        'spawn_rate': spawn_rate,
                        'duration': duration,
                        'config_key': config_key,
                    }
                )

        total_possible_configs = len(candidate_configs) + len(existing_configs)
        available_unique_configs = len(candidate_configs)
        ignored_existing = total_possible_configs - available_unique_configs

        if seed is not None:
            random.seed(seed)

        random.shuffle(candidate_configs)
        selected_configs = candidate_configs[:count]

        created_campaigns = []
        with transaction.atomic():
            for config in selected_configs:
                endpoint = config['endpoint']
                api = config['api']

                if endpoint.api_id != api.id:
                    raise CommandError('Endpoint API mismatch detected during campaign generation.')
                if api.user_id != user.id:
                    raise CommandError('API ownership mismatch detected during campaign generation.')
                if endpoint.api_id != api.id:
                    raise CommandError('Endpoint does not belong to the selected API.')
                if endpoint.api.user_id != user.id:
                    raise CommandError('Endpoint does not belong to the selected user.')
                if config['spawn_rate'] > config['number_of_users']:
                    continue

                campaign_name = (
                    f"Dataset {config['test_type']} - {api.name} - {endpoint.path} - {config['number_of_users']} users - {config['duration']}s"
                )

                campaign = CampagneTest.objects.create(
                    user=user,
                    api=api,
                    endpoint=endpoint,
                    name=campaign_name,
                    test_type=config['test_type'],
                    number_of_users=config['number_of_users'],
                    spawn_rate=config['spawn_rate'],
                    duration=config['duration'],
                    status=CampagneTest.Status.PENDING,
                )
                created_campaigns.append(
                    {
                        'id': campaign.id,
                        'name': campaign.name,
                        'api': api.name,
                        'endpoint': endpoint.path,
                        'test_type': config['test_type'],
                        'number_of_users': config['number_of_users'],
                        'spawn_rate': config['spawn_rate'],
                        'duration': config['duration'],
                    }
                )

        missing = max(0, count - len(created_campaigns))

        self.stdout.write(self.style.SUCCESS(f'Asked for: {count}'))
        self.stdout.write(self.style.SUCCESS(f'Available unique configurations: {available_unique_configs}'))
        self.stdout.write(self.style.SUCCESS(f'Created: {len(created_campaigns)}'))
        self.stdout.write(self.style.SUCCESS(f'Ignored because already existing: {ignored_existing}'))
        if missing > 0:
            self.stdout.write(self.style.WARNING(f'Missing: {missing}'))

        if created_campaigns:
            self.stdout.write(self.style.SUCCESS('Created campaigns:'))
            for campaign in created_campaigns:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"- #{campaign['id']} | {campaign['name']} | {campaign['test_type']} | users={campaign['number_of_users']} | spawn={campaign['spawn_rate']} | duration={campaign['duration']}s"
                    )
                )
        else:
            self.stdout.write(self.style.WARNING('No campaigns were created.'))

        if available_unique_configs < count:
            self.stdout.write(
                self.style.WARNING(
                    f'Not enough unique configurations available for {count} campaigns. Generated {len(created_campaigns)} campaigns.'
                )
            )
