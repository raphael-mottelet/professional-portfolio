import { notFound } from 'next/navigation';
import ProjectPage from '../../../components/pages/project-page';

export default async function Page({ params }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  return <ProjectPage id={id} />;
}
