import type { Car } from '../car/model';
import { api, type User } from '../../shared/api/client';

export type Inspection = {
  id: string;
  car: Car;
  photoName: string;
  note: string;
  createdAt: string;
};

type ApiCar = { id: number; user_id: number; brand: string; model: string; year: number; body: string | null };
type ApiInspection = { id: number; car_id: number; photo_name: string; notes: string | null; created_at: string };

async function listAll<T>(path: string): Promise<T[]> {
  const result: T[] = [];
  let page: T[];
  do {
    page = await api<T[]>(`${path}?offset=${result.length}&limit=100`);
    result.push(...page);
  } while (page.length === 100);
  return result;
}

export const inspectionRepository = {
  async list(): Promise<Inspection[]> {
    const [cars, inspections] = await Promise.all([listAll<ApiCar>('/cars'), listAll<ApiInspection>('/inspections')]);
    return inspections.map(item => {
      const car = cars.find(car => car.id === item.car_id);
      if (!car) throw new Error('Данные автомобиля изменились. Обновите историю.');
      return { id: String(item.id), car: { brand: car.brand, model: car.model, year: String(car.year), body: car.body ?? '' },
        photoName: item.photo_name, note: item.notes ?? '', createdAt: item.created_at };
    }).reverse();
  },
  async save(data: Pick<Inspection, 'car' | 'photoName' | 'note'>) {
    const user = await api<User>('/auth/me');
    const car = await api<ApiCar>('/cars', { method: 'POST', body: JSON.stringify({ ...data.car, year: Number(data.car.year), body: data.car.body || null, user_id: user.id }) });
    return api<ApiInspection>('/inspections', { method: 'POST', body: JSON.stringify({ car_id: car.id, photo_name: data.photoName, notes: data.note || null }) });
  },
  async remove(id: string) {
    await api(`/inspections/${id}`, { method: 'DELETE' });
  },
};
