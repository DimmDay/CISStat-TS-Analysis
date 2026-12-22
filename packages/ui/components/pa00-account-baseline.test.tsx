/** PA-00 characterization only. Both real page wrappers; mock transport/identity. */
import {render, screen, waitFor} from '@testing-library/react';
import StandaloneAccount from '../../../apps/standalone/app/account/page';
import EmbeddedAccount from '../../../apps/embedded/app/account/page';
import {DashboardPivot} from '../../../apps/standalone/components/DashboardPivot';
import {ProductHeader} from '../../../apps/standalone/components/ProductHeader';
import {PortalNavBar} from './PortalNavBar';
import {useAuth} from '../context/AuthContext';
import {teamRequest} from '../lib/team';
import baseline from '../../../tests/fixtures/pa00/admin-ui.json';

jest.mock('../context/AuthContext',()=>({useAuth:jest.fn()}));
jest.mock('../lib/team',()=>({teamRequest:jest.fn(),commandKey:()=> 'pa00-disposable-key'}));
const mockReplace=jest.fn();
jest.mock('next/navigation',()=>({usePathname:()=> '/',useRouter:()=>({replace:mockReplace})}));
const auth=useAuth as jest.Mock, request=teamRequest as jest.Mock;
const account={account_id:'pa00-account',tenant_id:'pa00-tenant',account_type:'mono',
 plan:'internal',seats:1,occupied:1,free_seats:0,entitlement_version:1,can_manage:true,
 members:[],invitations:[],seat_requests:[]};
beforeEach(()=>{
 mockReplace.mockClear();request.mockReset();
 auth.mockReturnValue({status:'authenticated',session:{role:'admin',subject_id:'pa00-admin',account_id:account.account_id}});
 request.mockImplementation(async(path='')=>path?account:{accounts:[account],current_account_id:account.account_id});
});
test.each([['standalone',StandaloneAccount],['embedded',EmbeddedAccount]] as const)('%s keeps legacy ADMIN account page',async(_,Page)=>{
 render(<Page/>);
 expect(screen.getByRole('heading',{name:baseline.account_heading})).toBeInTheDocument();
 await screen.findByText(/Подтверждённых мест/);
 for(const name of baseline.account_sections)expect(screen.getByRole('heading',{name})).toBeInTheDocument();
 expect(screen.getByRole('button',{name:baseline.convert_action})).toBeDisabled();
 expect(screen.queryByRole('tablist')).not.toBeInTheDocument();
 expect(request.mock.calls.map(call=>call[0]??'')).toEqual(['','/'+account.account_id]);
 expect(request.mock.calls.every(call=>call.length===0||call.length===1)).toBe(true);
});
test('recognized ADMIN pivot remains /account',async()=>{
 render(<DashboardPivot/>);
 await waitFor(()=>expect(mockReplace).toHaveBeenCalledWith(baseline.admin_pivot));
 expect(request).not.toHaveBeenCalled();
});
test('anonymous baseline still requires login; PA03 will add the guest shell explicitly',async()=>{
 auth.mockReturnValue({status:'anonymous',session:null});render(<DashboardPivot/>);
 await waitFor(()=>expect(mockReplace).toHaveBeenCalledWith(baseline.anonymous_pivot));
});
test('AUTH outage does not speculate a redirect or issue account reads',()=>{
 auth.mockReturnValue({status:'unavailable',session:null,refresh:jest.fn()});render(<DashboardPivot/>);
 expect(screen.getByRole('alert')).toHaveTextContent('Сервис авторизации недоступен');
 expect(mockReplace).not.toHaveBeenCalled();expect(request).not.toHaveBeenCalled();
});
test('both shell entry links and the standalone demo menu stay on the baseline targets',()=>{
 const {unmount}=render(<ProductHeader/>);
 expect(screen.getByRole('link',{name:'Вход в личный аккаунт'})).toHaveAttribute('href',baseline.standalone_entry);
 expect(screen.getByRole('link',{name:'Демо'})).toHaveAttribute('href',baseline.demo_entry);
 unmount();render(<PortalNavBar/>);
 expect(screen.getByRole('link',{name:'Вход в личный аккаунт'})).toHaveAttribute('href',baseline.embedded_entry);
});
