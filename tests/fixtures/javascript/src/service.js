export class BaseService {
  ping() {
    return "pong";
  }
}

export const helper = (msg) => {
  console.log(msg);
};
